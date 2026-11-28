from app.infrastructure.db.models.assinatura import AssinaturaModel
from app.infrastructure.db.models.usuario import UsuarioModel
from app.infrastructure.db.session import get_db
from app.infrastructure.pagamentos.mercadopago_client import MercadoPagoClient


def main() -> None:
    db = next(get_db())
    cliente = MercadoPagoClient()
    linhas = (
        db.query(UsuarioModel, AssinaturaModel)
        .outerjoin(AssinaturaModel, AssinaturaModel.usuario_id == UsuarioModel.id)
        .all()
    )
    for usuario, assinatura in linhas:
        todas = cliente.listar_assinaturas(usuario.email, str(usuario.id))
        autorizadas = [a for a in todas if a.get("status") == "authorized"]
        pendentes = [a for a in todas if a.get("status") == "pending"]
        id_banco = assinatura.mercadopago_preapproval_id if assinatura else None

        problemas = []
        for a in autorizadas:
            valor = a["auto_recurring"]["transaction_amount"]
            if a["id"] != id_banco:
                problemas.append(f"AUTORIZADA FORA DO BANCO ({a['id']}, R$ {valor})")
            elif assinatura and assinatura.renovacao_automatica is False:
                problemas.append(f"flag FALSE, mas autorizada no MP ({a['id']})")
        if len(pendentes) > 1:
            problemas.append(f"{len(pendentes)} pendentes")

        resumo = f"usuario {usuario.id}: autorizadas={len(autorizadas)} pendentes={len(pendentes)}"
        print(resumo + (" | " + "; ".join(problemas) if problemas else " | ok"))


if __name__ == "__main__":
    main()