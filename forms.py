from django import forms

from .models import Ativo, Local, Manutencao


class AtivoForm(forms.ModelForm):
    class Meta:
        model = Ativo
        fields = ["patrimonio", "descricao", "numero_serie", "categoria", "local", "status",
                  "data_aquisicao", "valor", "garantia_ate"]
        widgets = {"data_aquisicao": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                   "garantia_ate": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.setdefault("class", "form-select" if isinstance(f.widget, forms.Select) else "form-control")


class MovimentacaoForm(forms.Form):
    destino = forms.ModelChoiceField(Local.objects.all(), empty_label="Selecione o destino", widget=forms.Select(attrs={"class": "form-select"}))
    observacao = forms.CharField(max_length=200, required=False, label="Observação",
                                 widget=forms.TextInput(attrs={"class": "form-control"}))


class ManutencaoForm(forms.ModelForm):
    class Meta:
        model = Manutencao
        fields = ["tipo", "descricao"]
        widgets = {"tipo": forms.Select(attrs={"class": "form-select"}),
                   "descricao": forms.TextInput(attrs={"class": "form-control"})}


class FecharManutencaoForm(forms.Form):
    custo = forms.DecimalField(max_digits=12, decimal_places=2, min_value=0, initial=0,
                               widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}))
