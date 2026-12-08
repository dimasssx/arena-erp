"""Servico do Modulo de Vendas / Bar / Comandas / Loja."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any

from database.connection import get_connection, get_transaction
from repositories import (
    cadastro_repo,
    estoque_repo,
    financeiro_repo,
    operacional_repo,
    vendas_repo,
)
from services import BusinessRuleError


def _proximo_vencimento_mensalista(dia_vencimento: int | None, hoje: date) -> date:
    dia = int(dia_vencimento) if dia_vencimento else 10
    dia = max(1, min(28, dia))
    if hoje.day < dia:
        return date(hoje.year, hoje.month, dia)
    if hoje.month == 12:
        return date(hoje.year + 1, 1, dia)
    return date(hoje.year, hoje.month + 1, dia)


def listar_vendas(
    status: str | None = None,
    origem: str | None = None,
    forma_pagamento: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return vendas_repo.list_vendas(
            conn,
            status=status,
            origem=origem,
            forma_pagamento=forma_pagamento,
            data_inicio=data_inicio,
            data_fim=data_fim,
        )


def listar_itens_venda(venda_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return vendas_repo.list_venda_itens(conn, venda_id)


def abrir_comanda(
    origem: str,
    cliente_id: int | None,
    reserva_id: int | None,
    created_by: str,
) -> int:
    if origem not in ("BAR_BALCAO", "COMANDA_RESERVA", "LOJA"):
        raise BusinessRuleError("Origem da comanda invalida.")

    with get_transaction() as conn:
        cliente_resolvido = cliente_id
        if origem == "COMANDA_RESERVA":
            if not reserva_id:
                raise BusinessRuleError("Selecione uma reserva ativa para abrir uma Comanda de Reserva.")
            reserva = operacional_repo.get_reserva_by_id(conn, reserva_id)
            if not reserva or reserva["status"] not in ("AGENDADA", "EM_ANDAMENTO"):
                raise BusinessRuleError("A reserva selecionada nao esta ativa.")
            cliente_resolvido = int(reserva["cliente_id"])

        return vendas_repo.create_venda(
            conn,
            {
                "cliente_id": cliente_resolvido,
                "reserva_id": reserva_id if origem == "COMANDA_RESERVA" else None,
                "origem": origem,
                "created_by": created_by,
            },
        )


def adicionar_item_comanda(venda_id: int, produto_id: int, quantidade: float) -> float:
    qtd = float(quantidade)
    if qtd <= 0:
        raise BusinessRuleError("A quantidade deve ser maior que zero.")

    with get_transaction() as conn:
        venda = vendas_repo.get_venda_by_id(conn, venda_id, for_update=True)
        if not venda or venda["status"] != "ABERTA":
            raise BusinessRuleError("Apenas comandas ABERTAS podem receber itens.")

        produto = cadastro_repo.get_produto_by_id(conn, produto_id)
        if not produto or not produto["ativo"]:
            raise BusinessRuleError("Produto nao encontrado ou inativo.")
        if produto["categoria"] == "INSUMO" or float(produto["preco_venda"]) <= 0:
            raise BusinessRuleError(
                f"O item '{produto['nome']}' e um insumo interno ou esta sem preco de venda e nao pode ser vendido no PDV."
            )

        # REGRA 3: Validacao de estoque considerando o que ja esta nesta comanda
        itens_atuais = vendas_repo.list_venda_itens(conn, venda_id)
        qtd_ja_na_comanda = sum(
            float(it["quantidade"]) for it in itens_atuais if int(it["produto_id"]) == produto_id
        )
        estoque_atual = float(produto["estoque_atual"])
        if qtd_ja_na_comanda + qtd > estoque_atual:
            raise BusinessRuleError(
                f"Estoque insuficiente para '{produto['nome']}': disponivel {estoque_atual:.2f} "
                f"{produto['unidade']} (ja na comanda: {qtd_ja_na_comanda:.2f}, solicitado: {qtd:.2f})."
            )

        preco_unit = float(produto["preco_venda"])
        custo_unit = float(produto["custo_unitario"])
        subtotal = round(qtd * preco_unit, 2)

        vendas_repo.add_venda_item(
            conn,
            {
                "venda_id": venda_id,
                "produto_id": produto_id,
                "quantidade": qtd,
                "preco_unitario": preco_unit,
                "custo_unitario_momento": custo_unit,
                "subtotal": subtotal,
            },
        )
        return vendas_repo.recalculate_venda_total(conn, venda_id)


def remover_item_comanda(venda_id: int, item_id: int) -> float:
    with get_transaction() as conn:
        venda = vendas_repo.get_venda_by_id(conn, venda_id, for_update=True)
        if not venda or venda["status"] != "ABERTA":
            raise BusinessRuleError("Apenas comandas ABERTAS podem ter itens removidos.")
        vendas_repo.delete_venda_item(conn, item_id, venda_id)
        return vendas_repo.recalculate_venda_total(conn, venda_id)


def cancelar_comanda(venda_id: int) -> None:
    with get_transaction() as conn:
        venda = vendas_repo.get_venda_by_id(conn, venda_id, for_update=True)
        if not venda or venda["status"] != "ABERTA":
            raise BusinessRuleError("Apenas comandas ABERTAS podem ser canceladas.")
        vendas_repo.update_venda_status(conn, venda_id, "CANCELADA")


def finalizar_venda(
    venda_id: int,
    forma_pagamento: str,
    cliente_id_override: int | None,
    created_by: str,
) -> dict[str, Any]:
    """Finaliza a comanda em transacao atomica: Venda -> Estoque -> Financeiro."""
    formas_validas = ("PIX", "CARTAO_CREDITO", "CARTAO_DEBITO", "DINHEIRO", "CONTA_MENSALISTA")
    if forma_pagamento not in formas_validas:
        raise BusinessRuleError("Forma de pagamento invalida.")

    with get_transaction() as conn:
        venda = vendas_repo.get_venda_by_id(conn, venda_id, for_update=True)
        if not venda:
            raise BusinessRuleError("Comanda nao encontrada.")
        if venda["status"] != "ABERTA":
            raise BusinessRuleError(f"Comanda #{venda_id} nao esta ABERTA (status atual: {venda['status']}).")

        itens = vendas_repo.list_venda_itens(conn, venda_id)
        if not itens:
            raise BusinessRuleError("Nao e possivel finalizar uma comanda sem itens.")

        cliente_id_final = cliente_id_override or venda["cliente_id"]
        cliente_obj: dict[str, Any] | None = None
        if cliente_id_final:
            cliente_obj = cadastro_repo.get_cliente_by_id(conn, int(cliente_id_final))

        if forma_pagamento == "CONTA_MENSALISTA":
            if not cliente_obj or cliente_obj["tipo"] != "MENSALISTA":
                raise BusinessRuleError(
                    "Para finalizar em 'CONTA_MENSALISTA', selecione um cliente do tipo MENSALISTA."
                )
            financeiro_repo.sync_overdue_lancamentos(conn)
            inad = financeiro_repo.get_cliente_inadimplencia(conn, int(cliente_obj["id"]))
            if inad["qtd_titulos"] > 0:
                raise BusinessRuleError(
                    f"Fechamento em CONTA_MENSALISTA bloqueado: '{cliente_obj['nome']}' possui "
                    f"{inad['qtd_titulos']} titulo(s) vencido(s) (R$ {inad['total_aberto']:,.2f}). "
                    "Finalize em PIX, Cartao ou Dinheiro."
                )

        # 1. Revalida estoque agregado por produto com lock FOR UPDATE
        totais_por_produto: dict[int, float] = defaultdict(float)
        for item in itens:
            totais_por_produto[int(item["produto_id"])] += float(item["quantidade"])

        produtos_locked: dict[int, dict[str, Any]] = {}
        for prod_id, qtd_total in totais_por_produto.items():
            prod = cadastro_repo.get_produto_by_id(conn, prod_id, for_update=True)
            if not prod:
                raise BusinessRuleError(f"Produto ID {prod_id} nao encontrado.")
            if float(prod["estoque_atual"]) < qtd_total:
                raise BusinessRuleError(
                    f"Estoque insuficiente no fechamento para '{prod['nome']}': "
                    f"disponivel {float(prod['estoque_atual']):.2f}, necessario {qtd_total:.2f}."
                )
            produtos_locked[prod_id] = prod

        # 2. Para cada item: registra SAIDA_VENDA, decrementa estoque e grava custo_unitario_momento
        for item in itens:
            prod_id = int(item["produto_id"])
            prod = produtos_locked[prod_id]
            saldo_anterior = float(prod["estoque_atual"])
            qtd = float(item["quantidade"])
            saldo_novo = round(saldo_anterior - qtd, 2)
            custo_momento = float(prod["custo_unitario"])

            estoque_repo.insert_movimentacao(
                conn,
                {
                    "produto_id": prod_id,
                    "tipo": "SAIDA_VENDA",
                    "quantidade": qtd,
                    "saldo_anterior": saldo_anterior,
                    "saldo_novo": saldo_novo,
                    "referencia_modulo": "VENDAS",
                    "referencia_id": venda_id,
                    "motivo": f"Venda #{venda_id} ({venda['origem']})",
                    "created_by": created_by,
                },
            )
            cadastro_repo.update_produto_estoque_e_custo(conn, prod_id, novo_estoque=saldo_novo)
            vendas_repo.update_venda_item_custo(conn, int(item["id"]), custo_momento)
            # Atualiza saldo em memoria caso o mesmo produto apareca em mais de uma linha
            prod["estoque_atual"] = saldo_novo

        valor_total = vendas_repo.recalculate_venda_total(conn, venda_id)
        if valor_total <= 0:
            raise BusinessRuleError("O valor total da venda deve ser maior que zero para finalizar.")

        # 3. Atualiza status da venda para FINALIZADA
        vendas_repo.update_venda_finalizacao(conn, venda_id, forma_pagamento, cliente_id_final)

        # 4. Gera lancamento financeiro de RECEITA (VENDA_BAR_LOJA)
        hoje = date.today()
        if forma_pagamento == "CONTA_MENSALISTA" and cliente_obj:
            status_fin = "PENDENTE"
            data_venc = _proximo_vencimento_mensalista(cliente_obj["dia_vencimento_mensalidade"], hoje)
            data_pag = None
        else:
            status_fin = "PAGO"
            data_venc = hoje
            data_pag = hoje

        lancamento_id = financeiro_repo.create_lancamento(
            conn,
            {
                "tipo": "RECEITA",
                "categoria": "VENDA_BAR_LOJA",
                "descricao": f"Venda #{venda_id} ({venda['origem']})",
                "origem_modulo": "VENDAS",
                "origem_id": venda_id,
                "cliente_id": cliente_id_final,
                "fornecedor_id": None,
                "valor": valor_total,
                "data_vencimento": data_venc,
                "data_pagamento": data_pag,
                "status": status_fin,
                "forma_pagamento": forma_pagamento,
                "created_by": created_by,
            },
        )

        return {
            "venda_id": venda_id,
            "origem": venda["origem"],
            "cliente_nome": cliente_obj["nome"] if cliente_obj else "Consumidor Balcao",
            "forma_pagamento": forma_pagamento,
            "status_financeiro": status_fin,
            "data_vencimento": data_venc,
            "valor_total": valor_total,
            "lancamento_financeiro_id": lancamento_id,
            "itens": itens,
        }
