from django.contrib import admin

# Register your models here.
from django.contrib import admin

from .models import Categoria, ItemPedido, Pedido, Produto


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    search_fields = ["nome"]


@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ["nome", "categoria", "preco", "estoque", "ativo"]
    list_filter = ["categoria", "ativo"]
    search_fields = ["nome"]


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ["id", "cliente", "status", "criado_em"]
    list_filter = ["status"]
    inlines = [ItemPedidoInline]
