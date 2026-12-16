import csv
import io
from datetime import date, timedelta

import qrcode
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import AtivoForm, FecharManutencaoForm, ManutencaoForm, MovimentacaoForm
from .models import Ativo, Categoria, Local, Manutencao, Movimentacao
from .permissions import editor_required, pode_editar


@login_required
def painel(request):
    hoje = date.today()
    ativos = Ativo.objects.all()
    contexto = {
        "total": ativos.count(),
        "em_manutencao": ativos.filter(status=Ativo.MANUTENCAO).count(),
        "sem_responsavel": ativos.filter(local__responsavel__isnull=True).exclude(status=Ativo.BAIXADO).count(),
        "garantias": ativos.filter(garantia_ate__range=(hoje, hoje + timedelta(days=30))).count(),
        "por_categoria": Categoria.objects.annotate(qtd=Count("ativos")).filter(qtd__gt=0).order_by("-qtd"),
        "ultimas": Movimentacao.objects.select_related("ativo", "origem", "destino")[:5],
    }
    return render(request, "ativos/painel.html", contexto)


def _filtrar(request):
    qs = Ativo.objects.select_related("categoria", "local")
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(patrimonio__icontains=q) | Q(descricao__icontains=q) | Q(numero_serie__icontains=q))
    for campo in ("categoria", "local", "status"):
        valor = request.GET.get(campo, "")
        if valor:
            qs = qs.filter(**{f"{campo}{'' if campo == 'status' else '_id'}": valor})
    return qs


@login_required
def lista(request):
    qs = _filtrar(request)
    if request.GET.get("formato") == "csv":
        resp = HttpResponse(content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = 'attachment; filename="ativos.csv"'
        resp.write("\ufeff")
        w = csv.writer(resp, delimiter=";")
        w.writerow(["Patrimônio", "Descrição", "Nº de série", "Categoria", "Local", "Status", "Aquisição", "Valor"])
        for a in qs:
            w.writerow([a.patrimonio, a.descricao, a.numero_serie, a.categoria, a.local, a.get_status_display(),
                        a.data_aquisicao or "", a.valor or ""])
        return resp
    pagina = Paginator(qs, 20).get_page(request.GET.get("pagina"))
    params = request.GET.copy()
    params.pop("pagina", None)
    return render(request, "ativos/lista.html", {
        "pagina": pagina, "categorias": Categoria.objects.all(), "locais": Local.objects.all(),
        "status_opcoes": Ativo.STATUS, "filtros": request.GET, "querystring": params.urlencode(),
        "pode_editar": pode_editar(request.user)})


@login_required
def detalhe(request, pk):
    ativo = get_object_or_404(Ativo.objects.select_related("categoria", "local"), pk=pk)
    return render(request, "ativos/detalhe.html", {
        "ativo": ativo, "historico": ativo.historico(), "pode_editar": pode_editar(request.user),
        "mov_form": MovimentacaoForm(), "man_form": ManutencaoForm(),
        "manutencoes_abertas": ativo.manutencoes.filter(data_fechamento__isnull=True),
        "fechar_form": FecharManutencaoForm()})


@login_required
@editor_required
def novo(request):
    form = AtivoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ativo = form.save(commit=False)
        ativo.criado_por = request.user
        ativo.save()
        messages.success(request, "Ativo cadastrado. Imprima a etiqueta com o QR Code.")
        return redirect("detalhe", pk=ativo.pk)
    return render(request, "ativos/form.html", {"form": form, "titulo": "Cadastrar ativo"})


@login_required
@editor_required
def editar(request, pk):
    ativo = get_object_or_404(Ativo, pk=pk)
    form = AtivoForm(request.POST or None, instance=ativo)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Ativo atualizado.")
        return redirect("detalhe", pk=ativo.pk)
    return render(request, "ativos/form.html", {"form": form, "titulo": f"Editar {ativo.patrimonio}"})


@login_required
@editor_required
@require_POST
def movimentar(request, pk):
    ativo = get_object_or_404(Ativo, pk=pk)
    form = MovimentacaoForm(request.POST)
    if form.is_valid():
        try:
            ativo.movimentar(form.cleaned_data["destino"], request.user, form.cleaned_data["observacao"])
            messages.success(request, "Movimentação registrada.")
        except ValidationError as e:
            messages.error(request, " ".join(e.messages))
    else:
        messages.error(request, "Informe o local de destino.")
    return redirect("detalhe", pk=pk)


@login_required
@editor_required
@require_POST
def abrir_manutencao(request, pk):
    ativo = get_object_or_404(Ativo, pk=pk)
    form = ManutencaoForm(request.POST)
    if form.is_valid():
        try:
            ativo.abrir_manutencao(form.cleaned_data["tipo"], form.cleaned_data["descricao"], request.user)
            messages.success(request, "Manutenção registrada.")
        except ValidationError as e:
            messages.error(request, " ".join(e.messages))
    else:
        messages.error(request, "Descreva a manutenção.")
    return redirect("detalhe", pk=pk)


@login_required
@editor_required
@require_POST
def fechar_manutencao(request, pk):
    man = get_object_or_404(Manutencao, pk=pk)
    form = FecharManutencaoForm(request.POST)
    if form.is_valid():
        man.fechar(form.cleaned_data["custo"])
        messages.success(request, "Manutenção concluída.")
    return redirect("detalhe", pk=man.ativo_id)


@login_required
@editor_required
@require_POST
def baixar(request, pk):
    ativo = get_object_or_404(Ativo, pk=pk)
    ativo.baixar()
    messages.success(request, "Ativo baixado.")
    return redirect("detalhe", pk=pk)


@login_required
def qr_png(request, pk):
    ativo = get_object_or_404(Ativo, pk=pk)
    url = request.build_absolute_uri(f"/ativos/{ativo.pk}/")
    buf = io.BytesIO()
    qrcode.make(url, box_size=8, border=2).save(buf, format="PNG")
    return HttpResponse(buf.getvalue(), content_type="image/png")


@login_required
def etiqueta(request, pk):
    return render(request, "ativos/etiqueta.html", {"ativo": get_object_or_404(Ativo, pk=pk)})
