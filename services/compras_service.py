"""Servico do Modulo de Compras (integracao atomica com Estoque e Financeiro)."""

from __future__ import annotations

from datetime import date
from typing import Any

from database.connection import get_connection, get_transaction
from repositories import cadastro_repo, compras_repo, estoque_repo, financeiro_repo
from services import BusinessRuleError


def listar_compras(status: str | None = None) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return compras_repo.list_compras(conn, status=status)


def listar_itens_compra(compra_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return compras_repo.list_compra_itens(conn, compra_id)


def criar_pedido_compra(
    fornecedor_id: int,
    data_compra: date,
    data_vencimento_pagamento: date,
    itens: list[dict[str, Any]],
    observacao: str | None,
    created_by: str,
) -> int:
    if not itens:
        raise BusinessRuleError("Adicione pelo menos um item ao pedido de compra.")
    if data_vencimento_pagamento < data_compra:
        raise BusinessRuleError("A data de vencimento nao pode ser anterior a data da compra.")

    valor_total = 0.0
    itens_validados: list[dict[str, Any]] = []
    for item in itens:
        qtd = float(item["quantidade"])
        custo = float(item["custo_unitario"])
        if qtd <= 0:
            raise BusinessRuleError("A quantidade de cada item deve ser maior que zero.")
        if custo < 0:
            raise BusinessRuleError("O custo unitario nao pode ser negativo.")
        subtotal = round(qtd * custo, 2)
        valor_total += subtotal
        itens_validados.append(
            {
                "produto_id": int(item["produto_id"]),
                "quantidade": qtd,
                "custo_unitario": custo,
                "subtotal": subtotal,
            }
        )

    valor_total = round(valor_total, 2)
    if valor_total <= 0:
        raise BusinessRuleError("O valor total do pedido deve ser maior que zero.")

    with get_transaction() as conn:
        fornecedor = cadastro_repo.get_fornecedor_by_id(conn, fornecedor_id)
        if not fornecedor or not fornecedor["ativo"]:
            raise BusinessRuleError("Fornecedor selecionado nao encontrado ou inativo.")

        compra_id = compras_repo.create_compra(
            conn,
            {
                "fornecedor_id": fornecedor_id,
                "data_compra": data_compra,
                "data_vencimento_pagamento": data_vencimento_pagamento,
                "valor_total": valor_total,
                "observacao": (observacao or "").strip() or None,
                "created_by": created_by,
            },
        )
        for item in itens_validados:
            compras_repo.add_compra_item(conn, {"compra_id": compra_id, **item})

        return compra_id


def confirmar_recebimento_compra(compra_id: int, created_by: str) -> dict[str, Any]:
    """Confirma o recebimento em transacao unica: Compra -> Estoque -> Financeiro."""
    with get_transaction() as conn:
        compra = compras_repo.get_compra_by_id(conn, compra_id, for_update=True)
        if not compra:
            raise BusinessRuleError("Pedido de compra nao encontrado.")
        if compra["status"] != "PENDENTE":
            raise BusinessRuleError(
                f"Apenas compras PENDENTES podem ser recebidas (status atual: {compra['status']})."
            )

        itens = compras_repo.list_compra_itens(conn, compra_id)
        if not itens:
            raise BusinessRuleError("Este pedido nao possui itens vinculados.")

        # 1. Atualiza status da compra para RECEBIDA
        compras_repo.update_compra_status(conn, compra_id, "RECEBIDA")

        # 2. Para cada item: registra ENTRADA_COMPRA e atualiza estoque + custo unitario
        for item in itens:
            produto = cadastro_repo.get_produto_by_id(conn, int(item["produto_id"]), for_update=True)
            if not produto:
                raise BusinessRuleError(f"Produto ID {item['produto_id']} nao encontrado.")

            saldo_anterior = float(produto["estoque_atual"])
            quantidade = float(item["quantidade"])
            saldo_novo = round(saldo_anterior + quantidade, 2)
            custo_item = float(item["custo_unitario"])

            estoque_repo.insert_movimentacao(
                conn,
                {
                    "produto_id": int(item["produto_id"]),
                    "tipo": "ENTRADA_COMPRA",
                    "quantidade": quantidade,
                    "saldo_anterior": saldo_anterior,
                    "saldo_novo": saldo_novo,
                    "referencia_modulo": "COMPRAS",
                    "referencia_id": compra_id,
                    "motivo": f"Recebimento da Compra #{compra_id} ({compra['fornecedor_nome']})",
                    "created_by": created_by,
                },
            )
            cadastro_repo.update_produto_estoque_e_custo(
                conn,
                int(item["produto_id"]),
                novo_estoque=saldo_novo,
                novo_custo=custo_item,
            )

        # 3. Gera automaticamente DESPESA (COMPRA_ESTOQUE, PENDENTE) em lancamentos_financeiros
        lancamento_id = financeiro_repo.create_lancamento(
            conn,
            {
                "tipo": "DESPESA",
                "categoria": "COMPRA_ESTOQUE",
                "descricao": f"Compra #{compra_id} - {compra['fornecedor_nome']}",
                "origem_modulo": "COMPRAS",
                "origem_id": compra_id,
                "cliente_id": None,
                "fornecedor_id": int(compra["fornecedor_id"]),
                "valor": float(compra["valor_total"]),
                "data_vencimento": compra["data_vencimento_pagamento"],
                "data_pagamento": None,
                "status": "PENDENTE",
                "forma_pagamento": None,
                "created_by": created_by,
            },
        )

        return {
            "compra_id": compra_id,
            "itens_processados": len(itens),
            "valor_total": float(compra["valor_total"]),
            "lancamento_financeiro_id": lancamento_id,
        }


def cancelar_pedido_compra(compra_id: int) -> None:
    with get_transaction() as conn:
        compra = compras_repo.get_compra_by_id(conn, compra_id, for_update=True)
        if not compra:
            raise BusinessRuleError("Pedido de compra nao encontrado.")
        if compra["status"] != "PENDENTE":
            raise BusinessRuleError("Somente pedidos PENDENTES podem ser cancelados.")
        compras_repo.update_compra_status(conn, compra_id, "CANCELADA")
