from django.db import models

# Create your models here.
"""Models do catálogo e dos pedidos da padaria."""

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Categoria(models.Model):
    """Agrupa produtos, por exemplo Pães, Bolos ou Salgados."""

    nome = models.CharField("nome", max_length=80, unique=True)
    descricao = models.TextField("descrição", blank=True)

    class Meta:
        verbose_name = "categoria"
        verbose_name_plural = "categorias"
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Produto(models.Model):
    """Item vendido na padaria, sempre ligado a uma categoria."""

    UNIDADE_CHOICES = [
        ("un", "Unidade"),
        ("kg", "Quilo"),
        ("fatia", "Fatia"),
    ]

    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name="produtos",
        verbose_name="categoria",
    )
    nome = models.CharField("nome", max_length=120)
    preco = models.DecimalField(
        "preço",
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    estoque = models.PositiveIntegerField("estoque", default=0)
    unidade = models.CharField(
        "unidade",
        max_length=10,
        choices=UNIDADE_CHOICES,
        default="un",
    )
    ativo = models.BooleanField("ativo", default=True)
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "produto"
        verbose_name_plural = "produtos"
        ordering = ["nome"]

    def __str__(self):
        return f"{self.nome} ({self.categoria})"


class Pedido(models.Model):
    """Pedido de balcão. O histórico não depende de apagar produtos."""

    STATUS_CHOICES = [
        ("aberto", "Aberto"),
        ("preparo", "Em preparo"),
        ("pronto", "Pronto"),
        ("entregue", "Entregue"),
        ("cancelado", "Cancelado"),
    ]

    cliente = models.CharField("cliente", max_length=120)
    status = models.CharField(
        "status",
        max_length=12,
        choices=STATUS_CHOICES,
        default="aberto",
    )
    observacao = models.TextField("observação", blank=True)
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "pedido"
        verbose_name_plural = "pedidos"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"Pedido #{self.pk} — {self.cliente}"

    @property
    def total(self):
        """Soma dos subtotais dos itens."""
        return sum((item.subtotal for item in self.itens.all()), Decimal("0.00"))


class ItemPedido(models.Model):
    """Linha do pedido: qual produto, quantas unidades e a que preço."""

    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name="itens",
        verbose_name="pedido",
    )
    produto = models.ForeignKey(
        Produto,
        on_delete=models.PROTECT,
        related_name="itens_pedido",
        verbose_name="produto",
    )
    quantidade = models.PositiveIntegerField(
        "quantidade",
        validators=[MinValueValidator(1)],
    )
    preco_unitario = models.DecimalField(
        "preço unitário",
        max_digits=8,
        decimal_places=2,
    )

    class Meta:
        verbose_name = "item do pedido"
        verbose_name_plural = "itens do pedido"

    def __str__(self):
        return f"{self.quantidade}x {self.produto.nome}"

    @property
    def subtotal(self):
        """Quantidade vezes o preço gravado no momento da venda."""
        return self.quantidade * self.preco_unitario
