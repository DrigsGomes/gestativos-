import random
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from ativos.models import Ativo, Categoria, Local, Perfil

User = get_user_model()


class Command(BaseCommand):
    help = "Cria usuários e ativos FICTÍCIOS para demonstração (não usar dados reais)."

    def handle(self, *args, **opts):
        random.seed(7)
        usuarios = {}
        for nome, perfil, staff in [("admin", Perfil.ADMIN, True), ("gestor", Perfil.GESTOR, False), ("tecnico", Perfil.TECNICO, False)]:
            u, criado = User.objects.get_or_create(username=nome, defaults={"is_staff": staff, "is_superuser": nome == "admin"})
            if criado:
                u.set_password("gestativos123")
                u.save()
            Perfil.objects.update_or_create(usuario=u, defaults={"perfil": perfil})
            usuarios[nome] = u
        cats = {n: Categoria.objects.get_or_create(nome=n, defaults={"vida_util_meses": v})[0]
                for n, v in [("Notebook", 48), ("Câmera", 60), ("Switch", 84), ("Monitor", 60), ("Nobreak", 48)]}
        locais = [Local.objects.get_or_create(nome=n, defaults={"setor": s, "responsavel": r})[0] for n, s, r in [
            ("Estoque", "TI", usuarios["tecnico"]), ("Sala de Monitoramento", "CFTV", usuarios["tecnico"]),
            ("Rack 01", "Rede", usuarios["tecnico"]), ("Poço 0102", "Campo", None), ("Abrigo 01", "Energia", None)]]
        modelos = {"Notebook": "Notebook Dell Latitude", "Câmera": "Câmera IP bullet", "Switch": "Switch 24 portas",
                   "Monitor": "Monitor 24 pol.", "Nobreak": "Nobreak 1,5 kVA"}
        if Ativo.objects.exists():
            self.stdout.write("Já existem ativos; nada a fazer.")
            return
        for i in range(1, 31):
            cat = random.choice(list(cats.values()))
            aq = date.today() - timedelta(days=random.randint(60, 900))
            Ativo.objects.create(
                patrimonio=f"PAT-{i:04d}", descricao=modelos[cat.nome], numero_serie=f"SN{random.randint(100000, 999999)}",
                categoria=cat, local=random.choice(locais), status=random.choice(["disponivel", "em_uso", "em_uso", "em_uso"]),
                data_aquisicao=aq, valor=random.randint(800, 9000), garantia_ate=aq + timedelta(days=random.choice([365, 730, 1095])),
                criado_por=usuarios["admin"])
        self.stdout.write(self.style.SUCCESS("Dados de demonstração criados. Usuários: admin, gestor, tecnico (senha: gestativos123)."))
