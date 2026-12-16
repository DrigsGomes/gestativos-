from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Ativo, Categoria, Local, Manutencao, Perfil

User = get_user_model()


class BaseTest(TestCase):
    def setUp(self):
        self.tec = User.objects.create_user("tec", password="x")
        self.ges = User.objects.create_user("ges", password="x")
        Perfil.objects.filter(usuario=self.ges).update(perfil=Perfil.GESTOR)
        self.cat = Categoria.objects.create(nome="Notebook")
        self.l1 = Local.objects.create(nome="Estoque")
        self.l2 = Local.objects.create(nome="Sala TI", responsavel=self.tec)
        self.ativo = Ativo.objects.create(patrimonio="PAT-0001", descricao="Notebook Dell", categoria=self.cat, local=self.l1)


class RegrasDeNegocioTest(BaseTest):
    def test_patrimonio_unico(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Ativo.objects.create(patrimonio="PAT-0001", descricao="Outro", categoria=self.cat, local=self.l1)

    def test_movimentacao_atualiza_local_e_historico(self):
        self.ativo.movimentar(self.l2, self.tec, "teste")
        self.ativo.refresh_from_db()
        self.assertEqual(self.ativo.local, self.l2)
        self.assertEqual(self.ativo.movimentacoes.count(), 1)
        textos = [e["texto"] for e in self.ativo.historico()]
        self.assertTrue(any("Estoque para Sala TI" in t for t in textos))

    def test_destino_igual_origem_bloqueado(self):
        with self.assertRaises(ValidationError):
            self.ativo.movimentar(self.l1, self.tec)

    def test_ativo_baixado_nao_movimenta_nem_recebe_manutencao(self):
        self.ativo.baixar()
        with self.assertRaises(ValidationError):
            self.ativo.movimentar(self.l2, self.tec)
        with self.assertRaises(ValidationError):
            self.ativo.abrir_manutencao("corretiva", "x", self.tec)

    def test_manutencao_muda_status_e_volta_ao_concluir(self):
        man = self.ativo.abrir_manutencao("corretiva", "Troca de bateria", self.tec)
        self.ativo.refresh_from_db()
        self.assertEqual(self.ativo.status, Ativo.MANUTENCAO)
        man.fechar(150)
        self.ativo.refresh_from_db()
        self.assertEqual(self.ativo.status, Ativo.DISPONIVEL)
        self.assertEqual(Manutencao.objects.get().custo, 150)

    def test_garantia_vencendo(self):
        self.ativo.garantia_ate = date.today() + timedelta(days=10)
        self.assertTrue(self.ativo.garantia_vencendo)
        self.ativo.garantia_ate = date.today() + timedelta(days=90)
        self.assertFalse(self.ativo.garantia_vencendo)


class ViewsTest(BaseTest):
    def test_exige_login(self):
        r = self.client.get(reverse("painel"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/contas/login/", r["Location"])

    def test_painel_e_lista(self):
        self.client.force_login(self.tec)
        self.assertContains(self.client.get(reverse("painel")), "Total de ativos")
        r = self.client.get(reverse("lista"), {"q": "dell"})
        self.assertContains(r, "PAT-0001")
        r = self.client.get(reverse("lista"), {"q": "inexistente"})
        self.assertContains(r, "Nenhum ativo encontrado")

    def test_filtro_por_status_e_csv(self):
        self.client.force_login(self.tec)
        r = self.client.get(reverse("lista"), {"status": "baixado"})
        self.assertNotContains(r, "PAT-0001")
        r = self.client.get(reverse("lista"), {"formato": "csv"})
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("PAT-0001", r.content.decode("utf-8"))

    def test_qr_png(self):
        self.client.force_login(self.tec)
        r = self.client.get(reverse("qr_png", args=[self.ativo.pk]))
        self.assertEqual(r["Content-Type"], "image/png")
        self.assertTrue(r.content.startswith(b"\x89PNG"))

    def test_tecnico_cadastra_e_movimenta(self):
        self.client.force_login(self.tec)
        r = self.client.post(reverse("novo"), {"patrimonio": "PAT-0002", "descricao": "Monitor", "categoria": self.cat.pk,
                                               "local": self.l1.pk, "status": "disponivel"})
        self.assertEqual(r.status_code, 302)
        novo = Ativo.objects.get(patrimonio="PAT-0002")
        self.assertEqual(novo.criado_por, self.tec)
        self.client.post(reverse("movimentar", args=[novo.pk]), {"destino": self.l2.pk, "observacao": ""})
        novo.refresh_from_db()
        self.assertEqual(novo.local, self.l2)

    def test_gestor_nao_altera(self):
        self.client.force_login(self.ges)
        self.assertEqual(self.client.get(reverse("novo")).status_code, 403)
        r = self.client.post(reverse("movimentar", args=[self.ativo.pk]), {"destino": self.l2.pk})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.client.get(reverse("lista")).status_code, 200)
