"""Servico do Modulo Operacional (Reservas, Bloqueios de Inadimplencia/Sobreposicao e Manutencoes)."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from database.connection import get_connection, get_transaction
from repositories import cadastro_repo, financeiro_repo, operacional_repo
from services import BusinessRuleError


def _calcular_duracao_horas(hora_inicio: time, hora_fim: time) -> float:
    dt_ini = datetime.combine(date.today(), hora_inicio)
    dt_fim = datetime.combine(date.today(), hora_fim)
    return (dt_fim - dt_ini).total_seconds() / 3600.0


def _calcular_proximo_vencimento_mensalista(dia_vencimento: int | None, referencia: date) -> date:
    dia = int(dia_vencimento) if dia_vencimento else 10
    dia = max(1, min(28, dia))
    if referencia.day <= dia:
        return date(referencia.year, referencia.month, dia)
    if referencia.month == 12:
        return date(referencia.year + 1, 1, dia)
    return date(referencia.year, referencia.month + 1, dia)


def listar_reservas(
    data_inicio: date | None = None,
    data_fim: date | None = None,
    campo_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return operacional_repo.list_reservas(
            conn,
            data_inicio=data_inicio,
            data_fim=data_fim,
            campo_id=campo_id,
            status=status,
        )


def listar_reservas_ativas_para_comanda() -> list[dict[str, Any]]:
    with get_connection() as conn:
        return operacional_repo.list_reservas_ativas_para_comanda(conn)


def listar_detalhes_reserva(reserva_id: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    with get_connection() as conn:
        materiais = operacional_repo.list_reserva_materiais(conn, reserva_id)
        historico = operacional_repo.list_reserva_historico(conn, reserva_id)
        return materiais, historico


def criar_reserva(
    campo_id: int,
    cliente_id: int,
    data_reserva: date,
    hora_inicio: time,
    hora_fim: time,
    tipo_reserva: str,
    materiais_selecionados: list[dict[str, Any]],
    observacao: str | None,
    created_by: str,
) -> dict[str, Any]:
    """Cria uma reserva em transacao atomica aplicando regras de inadimplencia e sobreposicao."""
    if hora_fim <= hora_inicio:
        raise BusinessRuleError("A hora de termino deve ser posterior a hora de inicio.")
    if tipo_reserva not in ("AVULSA", "MENSALISTA"):
        raise BusinessRuleError("Tipo de reserva invalido.")

    duracao_horas = _calcular_duracao_horas(hora_inicio, hora_fim)
    if duracao_horas <= 0:
        raise BusinessRuleError("Duracao da reserva invalida.")

    with get_transaction() as conn:
        # Sincroniza titulos atrasados antes de checar inadimplencia
        financeiro_repo.sync_overdue_lancamentos(conn)

        cliente = cadastro_repo.get_cliente_by_id(conn, cliente_id)
        if not cliente or not cliente["ativo"]:
            raise BusinessRuleError("Cliente selecionado nao encontrado ou inativo.")

        if tipo_reserva == "MENSALISTA" and cliente["tipo"] != "MENSALISTA":
            raise BusinessRuleError(
                f"O cliente '{cliente['nome']}' esta cadastrado como AVULSO. "
                "Somente clientes MENSALISTAS podem usar tarifa/reserva MENSALISTA."
            )

        campo = cadastro_repo.get_campo_by_id(conn, campo_id)
        if not campo or campo["status"] != "ATIVO":
            raise BusinessRuleError(
                f"O campo selecionado nao esta disponivel para reservas (status: {campo['status'] if campo else 'inexistente'})."
            )

        # REGRA 1: Bloqueio por Inadimplencia
        inadimplencia = financeiro_repo.get_cliente_inadimplencia(conn, cliente_id)
        if inadimplencia["qtd_titulos"] > 0:
            raise BusinessRuleError(
                f"Reserva BLOQUEADA por inadimplencia: o cliente '{cliente['nome']}' possui "
                f"{inadimplencia['qtd_titulos']} titulo(s) vencido(s) totalizando "
                f"R$ {inadimplencia['total_aberto']:,.2f}. Regularize no modulo Financeiro antes de agendar."
            )

        # REGRA 2: Bloqueio de Sobreposicao (outras reservas e manutencoes)
        conflitos_res = operacional_repo.find_conflicting_reservas(
            conn, campo_id, data_reserva, hora_inicio, hora_fim
        )
        if conflitos_res:
            c = conflitos_res[0]
            raise BusinessRuleError(
                f"Conflito de horario: o campo '{campo['nome']}' ja possui a reserva #{c['id']} "
                f"({c['cliente_nome']}) das {str(c['hora_inicio'])[:5]} as {str(c['hora_fim'])[:5]}."
            )

        conflitos_man = operacional_repo.find_conflicting_manutencoes(
            conn, campo_id, data_reserva, hora_inicio, hora_fim
        )
        if conflitos_man:
            m = conflitos_man[0]
            raise BusinessRuleError(
                f"Conflito com manutencao: o campo '{campo['nome']}' esta bloqueado por manutencao "
                f"(#{m['id']} - {m['descricao']}) neste intervalo."
            )

        # Calculo do valor do campo
        tarifa = (
            float(campo["valor_hora_mensalista"])
            if tipo_reserva == "MENSALISTA"
            else float(campo["valor_hora_avulsa"])
        )
        valor_campo = round(duracao_horas * tarifa, 2)

        # Validacao e calculo de materiais de aluguel
        valor_materiais = 0.0
        materiais_para_gravar: list[dict[str, Any]] = []
        for mat_sel in materiais_selecionados:
            qtd = int(mat_sel["quantidade"])
            if qtd <= 0:
                continue
            mat_id = int(mat_sel["material_id"])
            material = cadastro_repo.get_material_by_id(conn, mat_id)
            if not material or not material["ativo"]:
                raise BusinessRuleError(f"Material ID {mat_id} nao encontrado ou inativo.")

            reservado = operacional_repo.get_material_reserved_qty(
                conn, mat_id, data_reserva, hora_inicio, hora_fim
            )
            disponivel = int(material["quantidade_total"]) - reservado
            if qtd > disponivel:
                raise BusinessRuleError(
                    f"Material '{material['nome']}' indisponivel na quantidade solicitada "
                    f"(solicitado: {qtd}, disponivel no horario: {max(0, disponivel)})."
                )

            val_unit = float(material["valor_aluguel"])
            valor_materiais += round(qtd * val_unit, 2)
            materiais_para_gravar.append(
                {
                    "material_id": mat_id,
                    "quantidade": qtd,
                    "valor_unitario": val_unit,
                }
            )

        valor_materiais = round(valor_materiais, 2)
        valor_total = round(valor_campo + valor_materiais, 2)

        # 1. Grava reserva
        reserva_id = operacional_repo.create_reserva(
            conn,
            {
                "campo_id": campo_id,
                "cliente_id": cliente_id,
                "data_reserva": data_reserva,
                "hora_inicio": hora_inicio,
                "hora_fim": hora_fim,
                "tipo_reserva": tipo_reserva,
                "valor_campo": valor_campo,
                "valor_materiais": valor_materiais,
                "valor_total": valor_total,
                "observacao": (observacao or "").strip() or None,
                "created_by": created_by,
            },
        )

        # 2. Grava materiais da reserva
        for mat in materiais_para_gravar:
            operacional_repo.add_reserva_material(conn, {"reserva_id": reserva_id, **mat})

        # 3. Grava registro inicial no historico append-only
        operacional_repo.insert_reserva_historico(
            conn,
            {
                "reserva_id": reserva_id,
                "status_anterior": None,
                "status_novo": "AGENDADA",
                "observacao": "Reserva criada no sistema.",
                "created_by": created_by,
            },
        )

        # 4. Gera lancamento(s) financeiro(s) de RECEITA
        data_venc = (
            _calcular_proximo_vencimento_mensalista(cliente["dia_vencimento_mensalidade"], data_reserva)
            if tipo_reserva == "MENSALISTA"
            else data_reserva
        )
        categoria_campo = "MENSALIDADE" if tipo_reserva == "MENSALISTA" else "RESERVA_CAMPO"

        if valor_campo > 0:
            financeiro_repo.create_lancamento(
                conn,
                {
                    "tipo": "RECEITA",
                    "categoria": categoria_campo,
                    "descricao": (
                        f"Reserva #{reserva_id} - {campo['nome']} ({data_reserva.strftime('%d/%m/%Y')} "
                        f"{hora_inicio.strftime('%H:%M')}-{hora_fim.strftime('%H:%M')})"
                    ),
                    "origem_modulo": "OPERACIONAL",
                    "origem_id": reserva_id,
                    "cliente_id": cliente_id,
                    "fornecedor_id": None,
                    "valor": valor_campo,
                    "data_vencimento": data_venc,
                    "data_pagamento": None,
                    "status": "PENDENTE",
                    "forma_pagamento": None,
                    "created_by": created_by,
                },
            )

        if valor_materiais > 0:
            financeiro_repo.create_lancamento(
                conn,
                {
                    "tipo": "RECEITA",
                    "categoria": "ALUGUEL_MATERIAL",
                    "descricao": f"Aluguel de materiais - Reserva #{reserva_id} ({campo['nome']})",
                    "origem_modulo": "OPERACIONAL",
                    "origem_id": reserva_id,
                    "cliente_id": cliente_id,
                    "fornecedor_id": None,
                    "valor": valor_materiais,
                    "data_vencimento": data_venc,
                    "data_pagamento": None,
                    "status": "PENDENTE",
                    "forma_pagamento": None,
                    "created_by": created_by,
                },
            )

        return {
            "reserva_id": reserva_id,
            "valor_campo": valor_campo,
            "valor_materiais": valor_materiais,
            "valor_total": valor_total,
        }


def alterar_status_reserva(
    reserva_id: int,
    novo_status: str,
    observacao: str | None,
    created_by: str,
) -> None:
    status_validos = ("AGENDADA", "EM_ANDAMENTO", "CONCLUIDA", "CANCELADA", "NO_SHOW")
    if novo_status not in status_validos:
        raise BusinessRuleError("Status de reserva invalido.")

    with get_transaction() as conn:
        reserva = operacional_repo.get_reserva_by_id(conn, reserva_id, for_update=True)
        if not reserva:
            raise BusinessRuleError("Reserva nao encontrada.")

        status_anterior = reserva["status"]
        if status_anterior == novo_status:
            raise BusinessRuleError(f"A reserva #{reserva_id} ja esta com o status {novo_status}.")

        transicoes_permitidas = {
            "AGENDADA": ("EM_ANDAMENTO", "CONCLUIDA", "CANCELADA", "NO_SHOW"),
            "EM_ANDAMENTO": ("CONCLUIDA", "CANCELADA"),
            "CONCLUIDA": (),
            "CANCELADA": (),
            "NO_SHOW": (),
        }
        if novo_status not in transicoes_permitidas.get(status_anterior, ()):
            raise BusinessRuleError(
                f"Transicao nao permitida: uma reserva '{status_anterior}' nao pode ser alterada para '{novo_status}'."
            )

        operacional_repo.update_reserva_status(conn, reserva_id, novo_status)
        operacional_repo.insert_reserva_historico(
            conn,
            {
                "reserva_id": reserva_id,
                "status_anterior": status_anterior,
                "status_novo": novo_status,
                "observacao": (observacao or "").strip() or f"Status alterado de {status_anterior} para {novo_status}.",
                "created_by": created_by,
            },
        )
        if novo_status == "CANCELADA":
            financeiro_repo.cancelar_lancamentos_por_origem(
                conn,
                origem_modulo="OPERACIONAL",
                origem_id=reserva_id,
                tipo="RECEITA",
            )


# ---------------------------------------------------------------------------
# MANUTENCOES
# ---------------------------------------------------------------------------
def listar_manutencoes(campo_id: int | None = None, status: str | None = None) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return operacional_repo.list_manutencoes(conn, campo_id=campo_id, status=status)


def listar_manutencoes_do_dia(data_ref: date) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return operacional_repo.list_manutencoes_por_data(conn, data_ref)


def registrar_manutencao(
    campo_id: int,
    data_inicio: date,
    hora_inicio: time,
    data_fim: date,
    hora_fim: time,
    descricao: str,
    custo: float,
    status: str,
    created_by: str,
) -> int:
    desc_clean = (descricao or "").strip()
    if not desc_clean:
        raise BusinessRuleError("Informe a descricao da manutencao.")
    if (data_fim < data_inicio) or (data_fim == data_inicio and hora_fim <= hora_inicio):
        raise BusinessRuleError("A data/hora de termino da manutencao deve ser posterior ao inicio.")
    if custo < 0:
        raise BusinessRuleError("O custo da manutencao nao pode ser negativo.")

    with get_transaction() as conn:
        campo = cadastro_repo.get_campo_by_id(conn, campo_id)
        if not campo:
            raise BusinessRuleError("Campo nao encontrado.")

        if status in ("AGENDADA", "EM_EXECUCAO"):
            conflitos = operacional_repo.find_reservas_conflitantes_com_manutencao(
                conn, campo_id, data_inicio, hora_inicio, data_fim, hora_fim
            )
            if conflitos:
                c = conflitos[0]
                raise BusinessRuleError(
                    f"Conflito de agenda: o campo '{campo['nome']}' ja possui a reserva ativa #{c['id']} "
                    f"({c['cliente_nome']} em {c['data_reserva'].strftime('%d/%m/%Y')} "
                    f"{str(c['hora_inicio'])[:5]}-{str(c['hora_fim'])[:5]}). Cancele ou reagende a reserva antes."
                )

        manutencao_id = operacional_repo.create_manutencao(
            conn,
            {
                "campo_id": campo_id,
                "data_inicio": data_inicio,
                "hora_inicio": hora_inicio,
                "data_fim": data_fim,
                "hora_fim": hora_fim,
                "descricao": desc_clean,
                "custo": round(float(custo), 2),
                "status": status,
                "created_by": created_by,
            },
        )

        if float(custo) > 0:
            financeiro_repo.create_lancamento(
                conn,
                {
                    "tipo": "DESPESA",
                    "categoria": "MANUTENCAO_CAMPO",
                    "descricao": f"Manutencao #{manutencao_id} - {campo['nome']}: {desc_clean}",
                    "origem_modulo": "OPERACIONAL",
                    "origem_id": manutencao_id,
                    "cliente_id": None,
                    "fornecedor_id": None,
                    "valor": round(float(custo), 2),
                    "data_vencimento": data_fim,
                    "data_pagamento": None,
                    "status": "PENDENTE",
                    "forma_pagamento": None,
                    "created_by": created_by,
                },
            )

        return manutencao_id


def alterar_status_manutencao(manutencao_id: int, novo_status: str) -> None:
    if novo_status not in ("AGENDADA", "EM_EXECUCAO", "CONCLUIDA", "CANCELADA"):
        raise BusinessRuleError("Status de manutencao invalido.")
    with get_transaction() as conn:
        operacional_repo.update_manutencao_status(conn, manutencao_id, novo_status)
        if novo_status == "CANCELADA":
            financeiro_repo.cancelar_lancamentos_por_origem(
                conn,
                origem_modulo="OPERACIONAL",
                origem_id=manutencao_id,
                tipo="DESPESA",
            )
