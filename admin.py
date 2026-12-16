from django.contrib import admin

from .models import Ativo, Categoria, Local, Manutencao, Movimentacao, Perfil

admin.site.site_header = "GestAtivos - Administração"
admin.site.register(Perfil)
admin.site.register(Categoria)
admin.site.register(Local)
admin.site.register(Movimentacao)
admin.site.register(Manutencao)


@admin.register(Ativo)
class AtivoAdmin(admin.ModelAdmin):
    list_display = ("patrimonio", "descricao", "categoria", "local", "status")
    list_filter = ("categoria", "local", "status")
    search_fields = ("patrimonio", "descricao", "numero_serie")
