"""Servico de Cadastros Base (validacoes de CPF/CNPJ/email e inativacao logica)."""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy.exc import IntegrityError

from database.connection import get_connection, get_transaction
from repositories import cadastro_repo
from services import BusinessRuleError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _clean_str(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


def _only_digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def _is_valid_cpf(digits: str) -> bool:
    if len(digits) != 11 or digits == digits[0] * 11:
        return False
    nums = [int(d) for d in digits]
    s1 = sum(nums[i] * (10 - i) for i in range(9)) % 11
    dv1 = 0 if s1 < 2 else 11 - s1
    if nums[9] != dv1:
        return False
    s2 = sum(nums[i] * (11 - i) for i in range(10)) % 11
    dv2 = 0 if s2 < 2 else 11 - s2
    return nums[10] == dv2


def _is_valid_cnpj(digits: str) -> bool:
    if len(digits) != 14 or digits == digits[0] * 14:
        return False
    nums = [int(d) for d in digits]
    w1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    s1 = sum(nums[i] * w1[i] for i in range(12)) % 11
    dv1 = 0 if s1 < 2 else 11 - s1
    if nums[12] != dv1:
        return False
    w2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    s2 = sum(nums[i] * w2[i] for i in range(13)) % 11
    dv2 = 0 if s2 < 2 else 11 - s2
    return nums[13] == dv2


def validar_e_formatar_cpf_cnpj(documento: str, somente_cnpj: bool = False) -> str:
    """Valida digitos verificadores de CPF/CNPJ e retorna no formato padrao."""
    digits = _only_digits(documento)
    if somente_cnpj:
        if not _is_valid_cnpj(digits):
            raise BusinessRuleError("CNPJ invalido. Informe um CNPJ com 14 digitos e digitos verificadores validos.")
        return f"{digits[:2]}.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-{digits[12:]}"

    if len(digits) == 11:
        if not _is_valid_cpf(digits):
            raise BusinessRuleError("CPF invalido. Verifique os digitos informados.")
        return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"
    if len(digits) == 14:
        if not _is_valid_cnpj(digits):
            raise BusinessRuleError("CNPJ invalido. Verifique os digitos informados.")
        return f"{digits[:2]}.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-{digits[12:]}"

    raise BusinessRuleError("Documento invalido. Informe um CPF (11 digitos) ou CNPJ (14 digitos) valido.")


def _validar_email_opcional(email: str | None) -> str | None:
    clean = _clean_str(email)
    if clean and not _EMAIL_RE.match(clean):
        raise BusinessRuleError("Formato de e-mail invalido (ex: nome@dominio.com).")
    return clean


def _validar_telefone_opcional(telefone: str | None) -> str | None:
    clean = _clean_str(telefone)
    if clean:
        digits = _only_digits(clean)
        if len(digits) < 8 or len(digits) > 13:
            raise BusinessRuleError("Telefone invalido. Informe DDD + numero (entre 8 e 13 digitos).")
    return clean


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
    if not nome_clean or len(nome_clean) < 3:
        raise BusinessRuleError("O nome do cliente e obrigatorio (minimo 3 caracteres).")
    doc_formatado = validar_e_formatar_cpf_cnpj(cpf_cnpj, somente_cnpj=False)
    tel_clean = _validar_telefone_opcional(telefone)
    email_clean = _validar_email_opcional(email)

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
                    "cpf_cnpj": doc_formatado,
                    "telefone": tel_clean,
                    "email": email_clean,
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
    if not nome_clean or len(nome_clean) < 3:
        raise BusinessRuleError("O nome do cliente e obrigatorio (minimo 3 caracteres).")
    doc_formatado = validar_e_formatar_cpf_cnpj(cpf_cnpj, somente_cnpj=False)
    tel_clean = _validar_telefone_opcional(telefone)
    email_clean = _validar_email_opcional(email)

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
                    "cpf_cnpj": doc_formatado,
                    "telefone": tel_clean,
                    "email": email_clean,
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
    if not razao_clean or len(razao_clean) < 3:
        raise BusinessRuleError("A Razao Social e obrigatoria (minimo 3 caracteres).")
    cnpj_formatado = validar_e_formatar_cpf_cnpj(cnpj, somente_cnpj=True)
    tel_clean = _validar_telefone_opcional(telefone)
    email_clean = _validar_email_opcional(email)

    try:
        with get_transaction() as conn:
            return cadastro_repo.create_fornecedor(
                conn,
                {
                    "razao_social": razao_clean,
                    "cnpj": cnpj_formatado,
                    "telefone": tel_clean,
                    "email": email_clean,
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
    if not razao_clean or len(razao_clean) < 3:
        raise BusinessRuleError("A Razao Social e obrigatoria (minimo 3 caracteres).")
    cnpj_formatado = validar_e_formatar_cpf_cnpj(cnpj, somente_cnpj=True)
    tel_clean = _validar_telefone_opcional(telefone)
    email_clean = _validar_email_opcional(email)

    try:
        with get_transaction() as conn:
            cadastro_repo.update_fornecedor(
                conn,
                fornecedor_id,
                {
                    "razao_social": razao_clean,
                    "cnpj": cnpj_formatado,
                    "telefone": tel_clean,
                    "email": email_clean,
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
    if valor_hora_avulsa <= 0 or valor_hora_mensalista <= 0:
        raise BusinessRuleError("Os valores de hora (avulsa e mensalista) devem ser maiores que zero.")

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
    if valor_hora_avulsa <= 0 or valor_hora_mensalista <= 0:
        raise BusinessRuleError("Os valores de hora (avulsa e mensalista) devem ser maiores que zero.")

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
    if categoria != "INSUMO" and preco_venda <= 0:
        raise BusinessRuleError("Produtos comercializaveis (Bebida, Snack, Artigo Esportivo) devem ter preco de venda maior que zero.")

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
    if categoria != "INSUMO" and preco_venda <= 0:
        raise BusinessRuleError("Produtos comercializaveis devem ter preco de venda maior que zero.")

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
