"""Servico do Modulo de Estoque (inventario, extrato e ajustes manuais)."""

from __future__ import annotations

from datetime import date
from typing import Any

from database.connection import get_connection, get_transaction
from repositories import cadastro_repo, estoque_repo
from services import BusinessRuleError


def listar_inventario(somente_ativos: bool = True) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return estoque_repo.list_inventario(conn, somente_ativos=somente_ativos)


def listar_movimentacoes(
    produto_id: int | None = None,
    tipo: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return estoque_repo.list_movimentacoes(
            conn,
            produto_id=produto_id,
            tipo=tipo,
            data_inicio=data_inicio,
            data_fim=data_fim,
        )


def realizar_ajuste_manual(
    produto_id: int,
    tipo: str,
    quantidade: float,
    motivo: str,
    created_by: str,
) -> dict[str, Any]:
    """Executa ajuste manual de inventario em transacao atomica."""
    if tipo not in ("AJUSTE_ENTRADA", "AJUSTE_SAIDA"):
        raise BusinessRuleError("Tipo de ajuste invalido. Use AJUSTE_ENTRADA ou AJUSTE_SAIDA.")
    if quantidade <= 0:
        raise BusinessRuleError("A quantidade do ajuste deve ser maior que zero.")
    motivo_clean = (motivo or "").strip()
    if len(motivo_clean) < 3:
        raise BusinessRuleError("Informe um motivo obrigatorio para o ajuste de estoque.")

    with get_transaction() as conn:
        produto = cadastro_repo.get_produto_by_id(conn, produto_id, for_update=True)
        if not produto:
            raise BusinessRuleError("Produto nao encontrado.")

        saldo_anterior = float(produto["estoque_atual"])
        qtd = float(quantidade)
        if tipo == "AJUSTE_ENTRADA":
            saldo_novo = round(saldo_anterior + qtd, 2)
        else:
            saldo_novo = round(saldo_anterior - qtd, 2)
            if saldo_novo < 0:
                raise BusinessRuleError(
                    f"Ajuste bloqueado: estoque atual de '{produto['nome']}' e {saldo_anterior:.2f} "
                    f"{produto['unidade']}, insuficiente para saida de {qtd:.2f}."
                )

        mov_id = estoque_repo.insert_movimentacao(
            conn,
            {
                "produto_id": produto_id,
                "tipo": tipo,
                "quantidade": qtd,
                "saldo_anterior": saldo_anterior,
                "saldo_novo": saldo_novo,
                "referencia_modulo": "ESTOQUE",
                "referencia_id": None,
                "motivo": motivo_clean,
                "created_by": created_by,
            },
        )
        cadastro_repo.update_produto_estoque_e_custo(conn, produto_id, novo_estoque=saldo_novo)

        return {
            "movimentacao_id": mov_id,
            "produto_nome": produto["nome"],
            "saldo_anterior": saldo_anterior,
            "saldo_novo": saldo_novo,
        }
