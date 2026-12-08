from django.shortcuts import render

# Create your views here.
"""Views de listagem, cadastro, edição e exclusão da padaria."""

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CategoriaForm, ItemPedidoForm, PedidoForm, ProdutoForm
from .models import Categoria, ItemPedido, Pedido, Produto


def home(request):
    """Painel com totais simples para a defesa."""
    contexto = {
        "total_produtos": Produto.objects.filter(ativo=True).count(),
        "total_pedidos_abertos": Pedido.objects.filter(
            status__in=["aberto", "preparo", "pronto"]
        ).count(),
        "categorias": Categoria.objects.count(),
    }
    return render(request, "loja/home.html", contexto)


def categoria_list(request):
    """Lista categorias."""
    categorias = Categoria.objects.all()
    return render(request, "loja/categoria_list.html", {"categorias": categorias})


def categoria_create(request):
    """Cadastra categoria."""
    form = CategoriaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Categoria cadastrada.")
        return redirect("loja:categoria_list")
    return render(request, "loja/categoria_form.html", {"form": form, "titulo": "Nova categoria"})


def categoria_update(request, pk):
    """Edita categoria existente."""
    categoria = get_object_or_404(Categoria, pk=pk)
    form = CategoriaForm(request.POST or None, instance=categoria)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Categoria atualizada.")
        return redirect("loja:categoria_list")
    return render(
        request,
        "loja/categoria_form.html",
        {"form": form, "titulo": "Editar categoria"},
    )


def categoria_delete(request, pk):
    """Exclui categoria se nenhum produto depender dela."""
    categoria = get_object_or_404(Categoria, pk=pk)
    if request.method == "POST":
        if categoria.produtos.exists():
            messages.error(
                request,
                "Não é possível excluir: existem produtos nesta categoria.",
            )
            return redirect("loja:categoria_list")
        categoria.delete()
        messages.success(request, "Categoria excluída.")
        return redirect("loja:categoria_list")
    return render(
        request,
        "loja/categoria_confirm_delete.html",
        {"categoria": categoria},
    )


def produto_list(request):
    """Lista produtos com filtro por nome e categoria."""
    busca = request.GET.get("q", "").strip()
    categoria_id = request.GET.get("categoria", "").strip()
    produtos = Produto.objects.select_related("categoria")
    if busca:
        produtos = produtos.filter(
            Q(nome__icontains=busca) | Q(categoria__nome__icontains=busca)
        )
    if categoria_id.isdigit():
        produtos = produtos.filter(categoria_id=int(categoria_id))
    contexto = {
        "produtos": produtos,
        "categorias": Categoria.objects.all(),
        "busca": busca,
        "categoria_id": categoria_id,
    }
    return render(request, "loja/produto_list.html", contexto)


def produto_create(request):
    """Cadastra produto."""
    form = ProdutoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Produto cadastrado.")
        return redirect("loja:produto_list")
    return render(request, "loja/produto_form.html", {"form": form, "titulo": "Novo produto"})


def produto_update(request, pk):
    """Edita produto."""
    produto = get_object_or_404(Produto, pk=pk)
    form = ProdutoForm(request.POST or None, instance=produto)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Produto atualizado.")
        return redirect("loja:produto_list")
    return render(
        request,
        "loja/produto_form.html",
        {"form": form, "titulo": "Editar produto"},
    )


def produto_delete(request, pk):
    """Exclui produto se ele não estiver em nenhum pedido."""
    produto = get_object_or_404(Produto, pk=pk)
    if request.method == "POST":
        if produto.itens_pedido.exists():
            messages.error(
                request,
                "Produto já vendido. Desative-o em vez de excluir.",
            )
            return redirect("loja:produto_list")
        produto.delete()
        messages.success(request, "Produto excluído.")
        return redirect("loja:produto_list")
    return render(
        request,
        "loja/produto_confirm_delete.html",
        {"produto": produto},
    )


def pedido_list(request):
    """Lista pedidos, com filtro opcional de status."""
    status = request.GET.get("status", "").strip()
    pedidos = Pedido.objects.all()
    if status:
        pedidos = pedidos.filter(status=status)
    return render(
        request,
        "loja/pedido_list.html",
        {"pedidos": pedidos, "status": status, "status_choices": Pedido.STATUS_CHOICES},
    )


def pedido_create(request):
    """Abre um pedido vazio; os itens entram na tela de detalhe."""
    form = PedidoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        pedido = form.save()
        messages.success(request, "Pedido aberto. Adicione os itens.")
        return redirect("loja:pedido_detail", pk=pedido.pk)
    return render(request, "loja/pedido_form.html", {"form": form, "titulo": "Novo pedido"})


def pedido_update(request, pk):
    """Altera cliente, status e observação."""
    pedido = get_object_or_404(Pedido, pk=pk)
    form = PedidoForm(request.POST or None, instance=pedido)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Pedido atualizado.")
        return redirect("loja:pedido_detail", pk=pedido.pk)
    return render(
        request,
        "loja/pedido_form.html",
        {"form": form, "titulo": "Editar pedido"},
    )


def pedido_detail(request, pk):
    """Mostra o pedido e permite incluir item com baixa de estoque."""
    pedido = get_object_or_404(Pedido, pk=pk)
    form = ItemPedidoForm(request.POST or None)
    if request.method == "POST" and pedido.status != "cancelado":
        if form.is_valid():
            item = form.save(commit=False)
            item.pedido = pedido
            item.preco_unitario = item.produto.preco
            item.produto.estoque -= item.quantidade
            item.produto.save()
            item.save()
            messages.success(request, "Item adicionado e estoque atualizado.")
            return redirect("loja:pedido_detail", pk=pedido.pk)
    elif request.method == "POST":
        messages.error(request, "Pedido cancelado não recebe itens.")
    return render(
        request,
        "loja/pedido_detail.html",
        {"pedido": pedido, "form": form, "itens": pedido.itens.select_related("produto")},
    )


def pedido_delete(request, pk):
    """Exclui pedido e devolve o estoque dos itens."""
    pedido = get_object_or_404(Pedido, pk=pk)
    if request.method == "POST":
        for item in pedido.itens.select_related("produto"):
            item.produto.estoque += item.quantidade
            item.produto.save()
        pedido.delete()
        messages.success(request, "Pedido excluído e estoque devolvido.")
        return redirect("loja:pedido_list")
    return render(request, "loja/pedido_confirm_delete.html", {"pedido": pedido})


@require_POST
def item_delete(request, pk):
    """Remove uma linha e devolve a quantidade ao estoque."""
    item = get_object_or_404(ItemPedido, pk=pk)
    pedido_id = item.pedido_id
    item.produto.estoque += item.quantidade
    item.produto.save()
    item.delete()
    messages.success(request, "Item removido.")
    return redirect("loja:pedido_detail", pk=pedido_id)
