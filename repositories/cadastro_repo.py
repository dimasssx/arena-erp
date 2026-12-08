"""Repositorio de Cadastros Base (Clientes, Fornecedores, Campos, Produtos, Materiais)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


# ---------------------------------------------------------------------------
# CLIENTES
# ---------------------------------------------------------------------------
def list_clientes(conn: Connection, somente_ativos: bool = False) -> list[dict[str, Any]]:
    where = "WHERE ativo = TRUE" if somente_ativos else ""
    rows = conn.execute(
        text(
            f"""
            SELECT id, nome, cpf_cnpj, telefone, email, tipo,
                   dia_vencimento_mensalidade, ativo, created_at
            FROM clientes
            {where}
            ORDER BY nome ASC
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]


def get_cliente_by_id(conn: Connection, cliente_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        text(
            """
            SELECT id, nome, cpf_cnpj, telefone, email, tipo,
                   dia_vencimento_mensalidade, ativo, created_at
            FROM clientes
            WHERE id = :id
            """
        ),
        {"id": cliente_id},
    ).mappings().first()
    return dict(row) if row else None


def create_cliente(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo)
                VALUES (:nome, :cpf_cnpj, :telefone, :email, :tipo, :dia_vencimento_mensalidade, TRUE)
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def update_cliente(conn: Connection, cliente_id: int, data: dict[str, Any]) -> None:
    params = {**data, "id": cliente_id}
    conn.execute(
        text(
            """
            UPDATE clientes
            SET nome = :nome,
                cpf_cnpj = :cpf_cnpj,
                telefone = :telefone,
                email = :email,
                tipo = :tipo,
                dia_vencimento_mensalidade = :dia_vencimento_mensalidade,
                ativo = :ativo
            WHERE id = :id
            """
        ),
        params,
    )


def set_cliente_ativo(conn: Connection, cliente_id: int, ativo: bool) -> None:
    conn.execute(
        text("UPDATE clientes SET ativo = :ativo WHERE id = :id"),
        {"id": cliente_id, "ativo": ativo},
    )


# ---------------------------------------------------------------------------
# FORNECEDORES
# ---------------------------------------------------------------------------
def list_fornecedores(conn: Connection, somente_ativos: bool = False) -> list[dict[str, Any]]:
    where = "WHERE ativo = TRUE" if somente_ativos else ""
    rows = conn.execute(
        text(
            f"""
            SELECT id, razao_social, cnpj, telefone, email, categoria_fornecimento, ativo, created_at
            FROM fornecedores
            {where}
            ORDER BY razao_social ASC
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]


def get_fornecedor_by_id(conn: Connection, fornecedor_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        text(
            """
            SELECT id, razao_social, cnpj, telefone, email, categoria_fornecimento, ativo, created_at
            FROM fornecedores
            WHERE id = :id
            """
        ),
        {"id": fornecedor_id},
    ).mappings().first()
    return dict(row) if row else None


def create_fornecedor(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO fornecedores (razao_social, cnpj, telefone, email, categoria_fornecimento, ativo)
                VALUES (:razao_social, :cnpj, :telefone, :email, :categoria_fornecimento, TRUE)
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def update_fornecedor(conn: Connection, fornecedor_id: int, data: dict[str, Any]) -> None:
    params = {**data, "id": fornecedor_id}
    conn.execute(
        text(
            """
            UPDATE fornecedores
            SET razao_social = :razao_social,
                cnpj = :cnpj,
                telefone = :telefone,
                email = :email,
                categoria_fornecimento = :categoria_fornecimento,
                ativo = :ativo
            WHERE id = :id
            """
        ),
        params,
    )


def set_fornecedor_ativo(conn: Connection, fornecedor_id: int, ativo: bool) -> None:
    conn.execute(
        text("UPDATE fornecedores SET ativo = :ativo WHERE id = :id"),
        {"id": fornecedor_id, "ativo": ativo},
    )


# ---------------------------------------------------------------------------
# CAMPOS
# ---------------------------------------------------------------------------
def list_campos(conn: Connection, somente_ativos: bool = False) -> list[dict[str, Any]]:
    where = "WHERE status = 'ATIVO'" if somente_ativos else ""
    rows = conn.execute(
        text(
            f"""
            SELECT id, nome, tipo_gramado, valor_hora_avulsa, valor_hora_mensalista, status, created_at
            FROM campos
            {where}
            ORDER BY nome ASC
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]


def get_campo_by_id(conn: Connection, campo_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        text(
            """
            SELECT id, nome, tipo_gramado, valor_hora_avulsa, valor_hora_mensalista, status, created_at
            FROM campos
            WHERE id = :id
            """
        ),
        {"id": campo_id},
    ).mappings().first()
    return dict(row) if row else None


def create_campo(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO campos (nome, tipo_gramado, valor_hora_avulsa, valor_hora_mensalista, status)
                VALUES (:nome, :tipo_gramado, :valor_hora_avulsa, :valor_hora_mensalista, :status)
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def update_campo(conn: Connection, campo_id: int, data: dict[str, Any]) -> None:
    params = {**data, "id": campo_id}
    conn.execute(
        text(
            """
            UPDATE campos
            SET nome = :nome,
                tipo_gramado = :tipo_gramado,
                valor_hora_avulsa = :valor_hora_avulsa,
                valor_hora_mensalista = :valor_hora_mensalista,
                status = :status
            WHERE id = :id
            """
        ),
        params,
    )


def set_campo_status(conn: Connection, campo_id: int, status: str) -> None:
    conn.execute(
        text("UPDATE campos SET status = :status WHERE id = :id"),
        {"id": campo_id, "status": status},
    )


# ---------------------------------------------------------------------------
# PRODUTOS
# ---------------------------------------------------------------------------
def list_produtos(conn: Connection, somente_ativos: bool = False) -> list[dict[str, Any]]:
    where = "WHERE ativo = TRUE" if somente_ativos else ""
    rows = conn.execute(
        text(
            f"""
            SELECT id, nome, categoria, unidade, custo_unitario, preco_venda,
                   estoque_atual, estoque_minimo, ativo, created_at
            FROM produtos
            {where}
            ORDER BY nome ASC
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]


def get_produto_by_id(conn: Connection, produto_id: int, for_update: bool = False) -> dict[str, Any] | None:
    lock = "FOR UPDATE" if for_update else ""
    row = conn.execute(
        text(
            f"""
            SELECT id, nome, categoria, unidade, custo_unitario, preco_venda,
                   estoque_atual, estoque_minimo, ativo, created_at
            FROM produtos
            WHERE id = :id
            {lock}
            """
        ),
        {"id": produto_id},
    ).mappings().first()
    return dict(row) if row else None


def create_produto(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO produtos (
                    nome, categoria, unidade, custo_unitario, preco_venda,
                    estoque_atual, estoque_minimo, ativo
                )
                VALUES (
                    :nome, :categoria, :unidade, :custo_unitario, :preco_venda,
                    :estoque_atual, :estoque_minimo, TRUE
                )
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def update_produto(conn: Connection, produto_id: int, data: dict[str, Any]) -> None:
    params = {**data, "id": produto_id}
    conn.execute(
        text(
            """
            UPDATE produtos
            SET nome = :nome,
                categoria = :categoria,
                unidade = :unidade,
                custo_unitario = :custo_unitario,
                preco_venda = :preco_venda,
                estoque_minimo = :estoque_minimo,
                ativo = :ativo
            WHERE id = :id
            """
        ),
        params,
    )


def set_produto_ativo(conn: Connection, produto_id: int, ativo: bool) -> None:
    conn.execute(
        text("UPDATE produtos SET ativo = :ativo WHERE id = :id"),
        {"id": produto_id, "ativo": ativo},
    )


def update_produto_estoque_e_custo(
    conn: Connection,
    produto_id: int,
    novo_estoque: float,
    novo_custo: float | None = None,
) -> None:
    if novo_custo is not None:
        conn.execute(
            text(
                """
                UPDATE produtos
                SET estoque_atual = :novo_estoque,
                    custo_unitario = :novo_custo
                WHERE id = :id
                """
            ),
            {"id": produto_id, "novo_estoque": novo_estoque, "novo_custo": novo_custo},
        )
    else:
        conn.execute(
            text("UPDATE produtos SET estoque_atual = :novo_estoque WHERE id = :id"),
            {"id": produto_id, "novo_estoque": novo_estoque},
        )


# ---------------------------------------------------------------------------
# MATERIAIS DE ALUGUEL
# ---------------------------------------------------------------------------
def list_materiais(conn: Connection, somente_ativos: bool = False) -> list[dict[str, Any]]:
    where = "WHERE ativo = TRUE" if somente_ativos else ""
    rows = conn.execute(
        text(
            f"""
            SELECT id, nome, quantidade_total, valor_aluguel, ativo, created_at
            FROM materiais_aluguel
            {where}
            ORDER BY nome ASC
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]


def get_material_by_id(conn: Connection, material_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        text(
            """
            SELECT id, nome, quantidade_total, valor_aluguel, ativo, created_at
            FROM materiais_aluguel
            WHERE id = :id
            """
        ),
        {"id": material_id},
    ).mappings().first()
    return dict(row) if row else None


def create_material(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO materiais_aluguel (nome, quantidade_total, valor_aluguel, ativo)
                VALUES (:nome, :quantidade_total, :valor_aluguel, TRUE)
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def update_material(conn: Connection, material_id: int, data: dict[str, Any]) -> None:
    params = {**data, "id": material_id}
    conn.execute(
        text(
            """
            UPDATE materiais_aluguel
            SET nome = :nome,
                quantidade_total = :quantidade_total,
                valor_aluguel = :valor_aluguel,
                ativo = :ativo
            WHERE id = :id
            """
        ),
        params,
    )


def set_material_ativo(conn: Connection, material_id: int, ativo: bool) -> None:
    conn.execute(
        text("UPDATE materiais_aluguel SET ativo = :ativo WHERE id = :id"),
        {"id": material_id, "ativo": ativo},
    )
