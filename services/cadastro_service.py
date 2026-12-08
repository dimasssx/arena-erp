"""Servico de Cadastros Base (validacoes e inativacao logica)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.exc import IntegrityError

from database.connection import get_connection, get_transaction
from repositories import cadastro_repo
from services import BusinessRuleError


def _clean_str(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


# ---------------------------------------------------------------------------
# CLIENTES
# ---------------------------------------------------------------------------
def listar_clientes(somente_ativos: bool = False) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return cadastro_repo.list_clientes(conn, somente_ativos=somente_ativos)


def criar_cliente(
    nome: str,
    cpf_cnpj: str,
    telefone: str | None,
    email: str | None,
    tipo: str,
    dia_vencimento_mensalidade: int | None,
) -> int:
    nome_clean = _clean_str(nome)
    doc_clean = _clean_str(cpf_cnpj)
    if not nome_clean:
        raise BusinessRuleError("O nome do cliente e obrigatorio.")
    if not doc_clean:
        raise BusinessRuleError("O CPF/CNPJ do cliente e obrigatorio.")
    if tipo not in ("AVULSO", "MENSALISTA"):
        raise BusinessRuleError("Tipo de cliente invalido.")

    dia_venc = dia_vencimento_mensalidade if tipo == "MENSALISTA" else None
    if tipo == "MENSALISTA":
        if dia_venc is None or not (1 <= int(dia_venc) <= 28):
            raise BusinessRuleError("Para clientes MENSALISTAS, informe um dia de vencimento entre 1 e 28.")

    try:
        with get_transaction() as conn:
            return cadastro_repo.create_cliente(
                conn,
                {
                    "nome": nome_clean,
                    "cpf_cnpj": doc_clean,
                    "telefone": _clean_str(telefone),
                    "email": _clean_str(email),
                    "tipo": tipo,
                    "dia_vencimento_mensalidade": dia_venc,
                },
            )
    except IntegrityError as exc:
        raise BusinessRuleError("Ja existe um cliente cadastrado com este CPF/CNPJ.") from exc


def atualizar_cliente(
    cliente_id: int,
    nome: str,
    cpf_cnpj: str,
    telefone: str | None,
    email: str | None,
    tipo: str,
    dia_vencimento_mensalidade: int | None,
    ativo: bool,
) -> None:
    nome_clean = _clean_str(nome)
    doc_clean = _clean_str(cpf_cnpj)
    if not nome_clean or not doc_clean:
        raise BusinessRuleError("Nome e CPF/CNPJ sao obrigatorios.")
    dia_venc = dia_vencimento_mensalidade if tipo == "MENSALISTA" else None
    if tipo == "MENSALISTA" and (dia_venc is None or not (1 <= int(dia_venc) <= 28)):
        raise BusinessRuleError("Dia de vencimento do mensalista deve estar entre 1 e 28.")

    try:
        with get_transaction() as conn:
            cadastro_repo.update_cliente(
                conn,
                cliente_id,
                {
                    "nome": nome_clean,
                    "cpf_cnpj": doc_clean,
                    "telefone": _clean_str(telefone),
                    "email": _clean_str(email),
                    "tipo": tipo,
                    "dia_vencimento_mensalidade": dia_venc,
                    "ativo": ativo,
                },
            )
    except IntegrityError as exc:
        raise BusinessRuleError("Ja existe outro cliente com este CPF/CNPJ.") from exc


def alterar_status_cliente(cliente_id: int, ativo: bool) -> None:
    with get_transaction() as conn:
        cadastro_repo.set_cliente_ativo(conn, cliente_id, ativo)


# ---------------------------------------------------------------------------
# FORNECEDORES
# ---------------------------------------------------------------------------
def listar_fornecedores(somente_ativos: bool = False) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return cadastro_repo.list_fornecedores(conn, somente_ativos=somente_ativos)


def criar_fornecedor(
    razao_social: str,
    cnpj: str,
    telefone: str | None,
    email: str | None,
    categoria_fornecimento: str | None,
) -> int:
    razao_clean = _clean_str(razao_social)
    cnpj_clean = _clean_str(cnpj)
    if not razao_clean or not cnpj_clean:
        raise BusinessRuleError("Razao Social e CNPJ sao obrigatorios.")

    try:
        with get_transaction() as conn:
            return cadastro_repo.create_fornecedor(
                conn,
                {
                    "razao_social": razao_clean,
                    "cnpj": cnpj_clean,
                    "telefone": _clean_str(telefone),
                    "email": _clean_str(email),
                    "categoria_fornecimento": _clean_str(categoria_fornecimento),
                },
            )
    except IntegrityError as exc:
        raise BusinessRuleError("Ja existe um fornecedor cadastrado com este CNPJ.") from exc


def atualizar_fornecedor(
    fornecedor_id: int,
    razao_social: str,
    cnpj: str,
    telefone: str | None,
    email: str | None,
    categoria_fornecimento: str | None,
    ativo: bool,
) -> None:
    razao_clean = _clean_str(razao_social)
    cnpj_clean = _clean_str(cnpj)
    if not razao_clean or not cnpj_clean:
        raise BusinessRuleError("Razao Social e CNPJ sao obrigatorios.")

    try:
        with get_transaction() as conn:
            cadastro_repo.update_fornecedor(
                conn,
                fornecedor_id,
                {
                    "razao_social": razao_clean,
                    "cnpj": cnpj_clean,
                    "telefone": _clean_str(telefone),
                    "email": _clean_str(email),
                    "categoria_fornecimento": _clean_str(categoria_fornecimento),
                    "ativo": ativo,
                },
            )
    except IntegrityError as exc:
        raise BusinessRuleError("Ja existe outro fornecedor com este CNPJ.") from exc


def alterar_status_fornecedor(fornecedor_id: int, ativo: bool) -> None:
    with get_transaction() as conn:
        cadastro_repo.set_fornecedor_ativo(conn, fornecedor_id, ativo)


# ---------------------------------------------------------------------------
# CAMPOS
# ---------------------------------------------------------------------------
def listar_campos(somente_ativos: bool = False) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return cadastro_repo.list_campos(conn, somente_ativos=somente_ativos)


def criar_campo(
    nome: str,
    tipo_gramado: str,
    valor_hora_avulsa: float,
    valor_hora_mensalista: float,
    status: str = "ATIVO",
) -> int:
    nome_clean = _clean_str(nome)
    gramado_clean = _clean_str(tipo_gramado)
    if not nome_clean or not gramado_clean:
        raise BusinessRuleError("Nome do campo e tipo de gramado sao obrigatorios.")
    if valor_hora_avulsa < 0 or valor_hora_mensalista < 0:
        raise BusinessRuleError("Valores de hora nao podem ser negativos.")

    try:
        with get_transaction() as conn:
            return cadastro_repo.create_campo(
                conn,
                {
                    "nome": nome_clean,
                    "tipo_gramado": gramado_clean,
                    "valor_hora_avulsa": valor_hora_avulsa,
                    "valor_hora_mensalista": valor_hora_mensalista,
                    "status": status,
                },
            )
    except IntegrityError as exc:
        raise BusinessRuleError("Ja existe um campo cadastrado com este nome.") from exc


def atualizar_campo(
    campo_id: int,
    nome: str,
    tipo_gramado: str,
    valor_hora_avulsa: float,
    valor_hora_mensalista: float,
    status: str,
) -> None:
    nome_clean = _clean_str(nome)
    gramado_clean = _clean_str(tipo_gramado)
    if not nome_clean or not gramado_clean:
        raise BusinessRuleError("Nome do campo e tipo de gramado sao obrigatorios.")
    if valor_hora_avulsa < 0 or valor_hora_mensalista < 0:
        raise BusinessRuleError("Valores de hora nao podem ser negativos.")

    try:
        with get_transaction() as conn:
            cadastro_repo.update_campo(
                conn,
                campo_id,
                {
                    "nome": nome_clean,
                    "tipo_gramado": gramado_clean,
                    "valor_hora_avulsa": valor_hora_avulsa,
                    "valor_hora_mensalista": valor_hora_mensalista,
                    "status": status,
                },
            )
    except IntegrityError as exc:
        raise BusinessRuleError("Ja existe outro campo com este nome.") from exc


def alterar_status_campo(campo_id: int, status: str) -> None:
    if status not in ("ATIVO", "MANUTENCAO", "INATIVO"):
        raise BusinessRuleError("Status de campo invalido.")
    with get_transaction() as conn:
        cadastro_repo.set_campo_status(conn, campo_id, status)


# ---------------------------------------------------------------------------
# PRODUTOS
# ---------------------------------------------------------------------------
def listar_produtos(somente_ativos: bool = False) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return cadastro_repo.list_produtos(conn, somente_ativos=somente_ativos)


def criar_produto(
    nome: str,
    categoria: str,
    unidade: str,
    custo_unitario: float,
    preco_venda: float,
    estoque_minimo: float,
) -> int:
    nome_clean = _clean_str(nome)
    unidade_clean = _clean_str(unidade) or "UN"
    if not nome_clean:
        raise BusinessRuleError("Nome do produto e obrigatorio.")
    if custo_unitario < 0 or preco_venda < 0 or estoque_minimo < 0:
        raise BusinessRuleError("Custo, preco e estoque minimo nao podem ser negativos.")

    try:
        with get_transaction() as conn:
            return cadastro_repo.create_produto(
                conn,
                {
                    "nome": nome_clean,
                    "categoria": categoria,
                    "unidade": unidade_clean.upper(),
                    "custo_unitario": custo_unitario,
                    "preco_venda": preco_venda,
                    "estoque_atual": 0.0,
                    "estoque_minimo": estoque_minimo,
                },
            )
    except IntegrityError as exc:
        raise BusinessRuleError("Ja existe um produto cadastrado com este nome.") from exc


def atualizar_produto(
    produto_id: int,
    nome: str,
    categoria: str,
    unidade: str,
    custo_unitario: float,
    preco_venda: float,
    estoque_minimo: float,
    ativo: bool,
) -> None:
    nome_clean = _clean_str(nome)
    unidade_clean = _clean_str(unidade) or "UN"
    if not nome_clean:
        raise BusinessRuleError("Nome do produto e obrigatorio.")
    if custo_unitario < 0 or preco_venda < 0 or estoque_minimo < 0:
        raise BusinessRuleError("Valores numericos nao podem ser negativos.")

    try:
        with get_transaction() as conn:
            cadastro_repo.update_produto(
                conn,
                produto_id,
                {
                    "nome": nome_clean,
                    "categoria": categoria,
                    "unidade": unidade_clean.upper(),
                    "custo_unitario": custo_unitario,
                    "preco_venda": preco_venda,
                    "estoque_minimo": estoque_minimo,
                    "ativo": ativo,
                },
            )
    except IntegrityError as exc:
        raise BusinessRuleError("Ja existe outro produto com este nome.") from exc


def alterar_status_produto(produto_id: int, ativo: bool) -> None:
    with get_transaction() as conn:
        cadastro_repo.set_produto_ativo(conn, produto_id, ativo)


# ---------------------------------------------------------------------------
# MATERIAIS DE ALUGUEL
# ---------------------------------------------------------------------------
def listar_materiais(somente_ativos: bool = False) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return cadastro_repo.list_materiais(conn, somente_ativos=somente_ativos)


def criar_material(nome: str, quantidade_total: int, valor_aluguel: float) -> int:
    nome_clean = _clean_str(nome)
    if not nome_clean:
        raise BusinessRuleError("Nome do material e obrigatorio.")
    if quantidade_total < 0 or valor_aluguel < 0:
        raise BusinessRuleError("Quantidade e valor de aluguel nao podem ser negativos.")

    try:
        with get_transaction() as conn:
            return cadastro_repo.create_material(
                conn,
                {
                    "nome": nome_clean,
                    "quantidade_total": int(quantidade_total),
                    "valor_aluguel": valor_aluguel,
                },
            )
    except IntegrityError as exc:
        raise BusinessRuleError("Ja existe um material cadastrado com este nome.") from exc


def atualizar_material(
    material_id: int,
    nome: str,
    quantidade_total: int,
    valor_aluguel: float,
    ativo: bool,
) -> None:
    nome_clean = _clean_str(nome)
    if not nome_clean:
        raise BusinessRuleError("Nome do material e obrigatorio.")
    if quantidade_total < 0 or valor_aluguel < 0:
        raise BusinessRuleError("Quantidade e valor de aluguel nao podem ser negativos.")

    try:
        with get_transaction() as conn:
            cadastro_repo.update_material(
                conn,
                material_id,
                {
                    "nome": nome_clean,
                    "quantidade_total": int(quantidade_total),
                    "valor_aluguel": valor_aluguel,
                    "ativo": ativo,
                },
            )
    except IntegrityError as exc:
        raise BusinessRuleError("Ja existe outro material com este nome.") from exc


def alterar_status_material(material_id: int, ativo: bool) -> None:
    with get_transaction() as conn:
        cadastro_repo.set_material_ativo(conn, material_id, ativo)
