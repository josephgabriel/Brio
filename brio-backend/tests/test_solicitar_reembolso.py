from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.application.use_cases.solicitar_reembolso import SolicitarReembolso
from app.infrastructure.db.models.assinatura import StatusAssinatura
from app.infrastructure.pagamentos.mercadopago_client import ErroMercadoPago


class RepoAssinatura:
    def __init__(self, assinatura):
        self.assinatura = assinatura
        self.atualizada = False

    def buscar_por_usuario(self, _):
        return self.assinatura

    def atualizar(self, assinatura):
        self.atualizada = True


class RepoPagamento:
    def primeiro_pagamento_da_assinatura(self, _):
        return SimpleNamespace(criado_em=datetime.now(timezone.utc), mercadopago_payment_id="123")


class MPQueRecusaOReembolso:
    def __init__(self):
        self.chamadas = []

    def cancelar_todas(self, email, referencia):
        self.chamadas.append("cancelar_todas")

    def cancelar_preapproval(self, preapproval_id):
        self.chamadas.append("cancelar")

    def reembolsar_pagamento(self, payment_id):
        self.chamadas.append("reembolsar")
        raise ErroMercadoPago("recusado")


def test_reembolso_recusado_nao_altera_o_banco_e_cancela_antes_de_devolver():
    assinatura = SimpleNamespace(
        id=1,
        status=StatusAssinatura.ATIVA,
        renovacao_automatica=True,
        data_expiracao=None,
        mercadopago_preapproval_id="abc",
    )
    repo = RepoAssinatura(assinatura)
    mp = MPQueRecusaOReembolso()

    with pytest.raises(ErroMercadoPago):
        SolicitarReembolso(repo, RepoPagamento(), mp).executar(usuario_id=1, email="a@b.com")

    assert mp.chamadas == ["cancelar_todas", "cancelar", "reembolsar"]
    assert assinatura.status == StatusAssinatura.ATIVA
    assert repo.atualizada is False