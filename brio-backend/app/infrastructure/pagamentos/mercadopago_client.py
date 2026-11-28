import logging

import mercadopago

from app.infrastructure.config import settings

logger = logging.getLogger(__name__)

STATUS_CANCELADO = ("cancelled", "canceled")


class ErroMercadoPago(Exception):
    pass


def _exigir_sucesso(resposta: dict, acao: str) -> dict:
    """O SDK não levanta erro quando a API recusa: devolve um dicionário com 'status'."""
    status = resposta.get("status")
    if not isinstance(status, int) or not 200 <= status < 300:
        logger.error(
            "Mercado Pago recusou ao %s: status=%s corpo=%s", acao, status, resposta.get("response")
        )
        raise ErroMercadoPago(f"Não foi possível {acao} agora. Tente novamente em instantes.")
    return resposta["response"]


class MercadoPagoClient:
    """
    Única classe do projeto que fala com a API do Mercado Pago --
    todo o resto do sistema (use cases, domain) nunca importa o SDK
    do MP diretamente, só essa classe.

    Regra: nenhuma chamada daqui falha em silêncio. Se o Mercado Pago recusar,
    levanta ErroMercadoPago, e quem chamou nunca segue como se tivesse dado certo.
    """

    def __init__(self) -> None:
        self._sdk = mercadopago.SDK(settings.mercadopago_access_token)

    # ---------- Assinaturas ----------

    def criar_preapproval(
        self,
        email_pagador: str,
        valor: float,
        frequencia_meses: int,
        motivo: str,
        referencia_externa: str,
        back_url: str,
        notification_url: str,
    ) -> dict:
        corpo = {
            "reason": motivo,
            "external_reference": referencia_externa,
            "payer_email": email_pagador,
            "back_url": back_url,
            "notification_url": notification_url,
            "auto_recurring": {
                "frequency": frequencia_meses,
                "frequency_type": "months",
                "transaction_amount": valor,
                "currency_id": "BRL",
            },
            "status": "pending",
        }
        return _exigir_sucesso(self._sdk.preapproval().create(corpo), "criar a assinatura")

    def obter_preapproval(self, preapproval_id: str) -> dict:
        return _exigir_sucesso(
            self._sdk.preapproval().get(preapproval_id), "consultar a assinatura"
        )

    def cancelar_preapproval(self, preapproval_id: str) -> None:
        atual = self.obter_preapproval(preapproval_id)
        if atual.get("status") in STATUS_CANCELADO:
            return

        _exigir_sucesso(
            self._sdk.preapproval().update(preapproval_id, {"status": "cancelled"}),
            "cancelar a assinatura",
        )

        depois = self.obter_preapproval(preapproval_id)
        if depois.get("status") not in STATUS_CANCELADO:
            logger.error(
                "Cancelamento não confirmado: id=%s status=%s", preapproval_id, depois.get("status")
            )
            raise ErroMercadoPago(
                "O Mercado Pago não confirmou o cancelamento. Tente novamente em instantes."
            )

    def listar_assinaturas(
        self, email_pagador: str, referencia_externa: str, status: str | None = None
    ) -> list[dict]:
        filtros: dict = {"payer_email": email_pagador, "limit": 50}
        if status:
            filtros["status"] = status
        corpo = _exigir_sucesso(self._sdk.preapproval().search(filtros), "listar as assinaturas")
        return [
            a
            for a in corpo.get("results", [])
            if str(a.get("external_reference")) == referencia_externa
        ]

    def cancelar_todas(self, email_pagador: str, referencia_externa: str) -> int:
        """Cancela toda assinatura viva deste usuário. Devolve quantas cancelou."""
        canceladas = 0
        for assinatura in self.listar_assinaturas(email_pagador, referencia_externa):
            estado = assinatura.get("status")
            if estado not in ("pending", "authorized", "paused"):
                continue
            try:
                self.cancelar_preapproval(assinatura["id"])
                canceladas += 1
            except ErroMercadoPago:
                if estado == "pending":
                    # Pendente não cobra: uma falha aqui não deve travar o resto
                    logger.warning("Não foi possível cancelar a pendente %s", assinatura["id"])
                    continue
                raise
        return canceladas

    # ---------- Pagamentos ----------

    def obter_pagamento(self, payment_id: str) -> dict:
        return _exigir_sucesso(self._sdk.payment().get(payment_id), "consultar o pagamento")

    def reembolsar_pagamento(self, payment_id: str) -> None:
        pagamento = self.obter_pagamento(payment_id)
        if pagamento.get("status") == "refunded":
            return  # já devolvido (por exemplo, pelo painel): não há nada a fazer

        _exigir_sucesso(self._sdk.refund().create(payment_id), "devolver o pagamento")