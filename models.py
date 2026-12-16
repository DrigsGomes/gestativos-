from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone


class Perfil(models.Model):
    ADMIN, GESTOR, TECNICO = "admin", "gestor", "tecnico"
    PERFIS = [(ADMIN, "Administrador"), (GESTOR, "Gestor"), (TECNICO, "Técnico")]

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil")
    perfil = models.CharField(max_length=10, choices=PERFIS, default=TECNICO)

    def __str__(self):
        return f"{self.usuario} ({self.get_perfil_display()})"


class Categoria(models.Model):
    nome = models.CharField(max_length=80, unique=True)
    vida_util_meses = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Local(models.Model):
    nome = models.CharField(max_length=100, unique=True)
    setor = models.CharField(max_length=80, blank=True)
    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="locais")

    class Meta:
        ordering = ["nome"]
        verbose_name_plural = "locais"

    def __str__(self):
        return self.nome


class Ativo(models.Model):
    DISPONIVEL, EM_USO, MANUTENCAO, BAIXADO = "disponivel", "em_uso", "manutencao", "baixado"
    STATUS = [(DISPONIVEL, "Disponível"), (EM_USO, "Em uso"), (MANUTENCAO, "Em manutenção"), (BAIXADO, "Baixado")]

    patrimonio = models.CharField("nº de patrimônio", max_length=30, unique=True)
    descricao = models.CharField("descrição", max_length=200)
    numero_serie = models.CharField("nº de série", max_length=80, blank=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="ativos")
    local = models.ForeignKey(Local, on_delete=models.PROTECT, related_name="ativos")
    status = models.CharField(max_length=12, choices=STATUS, default=DISPONIVEL)
    data_aquisicao = models.DateField("data de aquisição", null=True, blank=True)
    valor = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    garantia_ate = models.DateField("garantia até", null=True, blank=True)
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["patrimonio"]

    def __str__(self):
        return f"{self.patrimonio} - {self.descricao}"

    @transaction.atomic
    def movimentar(self, destino, usuario, observacao=""):
        """Registra a movimentação e atualiza o local atual (regras de negócio RF05)."""
        if self.status == self.BAIXADO:
            raise ValidationError("Ativo baixado não pode ser movimentado.")
        if destino.pk == self.local_id:
            raise ValidationError("O destino deve ser diferente do local atual.")
        mov = Movimentacao.objects.create(ativo=self, origem=self.local, destino=destino, usuario=usuario,
                                          observacao=observacao)
        self.local = destino
        self.save(update_fields=["local"])
        return mov

    @transaction.atomic
    def abrir_manutencao(self, tipo, descricao, usuario):
        if self.status == self.BAIXADO:
            raise ValidationError("Ativo baixado não pode receber manutenção.")
        man = Manutencao.objects.create(ativo=self, tipo=tipo, descricao=descricao, usuario=usuario)
        self.status = self.MANUTENCAO
        self.save(update_fields=["status"])
        return man

    def baixar(self):
        self.status = self.BAIXADO
        self.save(update_fields=["status"])

    @property
    def garantia_vencendo(self):
        return self.garantia_ate is not None and 0 <= (self.garantia_ate - date.today()).days <= 30

    def historico(self):
        """Eventos do ativo em ordem cronológica decrescente (RF07)."""
        eventos = [{"data": self.criado_em, "texto": "Ativo cadastrado", "quem": self.criado_por}]
        for m in self.movimentacoes.select_related("origem", "destino", "usuario"):
            eventos.append({"data": m.data_hora, "texto": f"Movimentado: {m.origem} para {m.destino}"
                            + (f" ({m.observacao})" if m.observacao else ""), "quem": m.usuario})
        for m in self.manutencoes.select_related("usuario"):
            fim = f", concluída em {m.data_fechamento:%d/%m/%Y}" if m.data_fechamento else ", em andamento"
            eventos.append({"data": m.criada_em,
                            "texto": f"Manutenção {m.get_tipo_display().lower()}: {m.descricao}{fim}", "quem": m.usuario})
        return sorted(eventos, key=lambda e: e["data"], reverse=True)


class Movimentacao(models.Model):
    ativo = models.ForeignKey(Ativo, on_delete=models.CASCADE, related_name="movimentacoes")
    origem = models.ForeignKey(Local, on_delete=models.PROTECT, related_name="+")
    destino = models.ForeignKey(Local, on_delete=models.PROTECT, related_name="+")
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    data_hora = models.DateTimeField(default=timezone.now)
    observacao = models.CharField("observação", max_length=200, blank=True)

    class Meta:
        ordering = ["-data_hora"]
        verbose_name = "movimentação"
        verbose_name_plural = "movimentações"


class Manutencao(models.Model):
    PREVENTIVA, CORRETIVA = "preventiva", "corretiva"
    TIPOS = [(PREVENTIVA, "Preventiva"), (CORRETIVA, "Corretiva")]

    ativo = models.ForeignKey(Ativo, on_delete=models.CASCADE, related_name="manutencoes")
    tipo = models.CharField(max_length=12, choices=TIPOS, default=CORRETIVA)
    descricao = models.CharField("descrição", max_length=300)
    data_abertura = models.DateField(default=date.today)
    criada_em = models.DateTimeField(auto_now_add=True)
    data_fechamento = models.DateField(null=True, blank=True)
    custo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-data_abertura", "-id"]
        verbose_name = "manutenção"
        verbose_name_plural = "manutenções"

    @transaction.atomic
    def fechar(self, custo=0):
        self.data_fechamento = date.today()
        self.custo = custo
        self.save()
        if not self.ativo.manutencoes.filter(data_fechamento__isnull=True).exists() and self.ativo.status == Ativo.MANUTENCAO:
            self.ativo.status = Ativo.DISPONIVEL
            self.ativo.save(update_fields=["status"])
