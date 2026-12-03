from decimal import Decimal


def normalizar_serie(serie: str) -> str:
    return " ".join(serie.upper().split())


def normalizar_numero(numero: str) -> str:
    return numero.strip()


def normalizar_documento_identidad(doc_num: str) -> str:
    return doc_num.strip()


def normalizar_referencias(referencias) -> list[dict]:
    claves = dict.fromkeys(
        (referencia["ref_tip"], referencia["ref_ext"].strip())
        for referencia in referencias
    )
    return [{"ref_tip": tipo, "ref_ext": externo} for tipo, externo in claves]


def construir_huella_alta(datos: dict) -> dict:
    """Construye una huella JSON a partir de datos validados o persistidos."""
    referencias = datos.get("referencias_compra")
    if referencias is None:
        orden_compra = datos.get("referencia_compra_oc", "").strip()
        referencias = [{"ref_tip": "OC", "ref_ext": orden_compra}] if orden_compra else []
    return {
        "proveedor": getattr(datos["proveedor"], "pk", datos["proveedor"]),
        "tipo_comprobante": getattr(datos["tipo_comprobante"], "pk", datos["tipo_comprobante"]),
        "obl_doc_ser": normalizar_serie(datos.get("obl_doc_ser", "")),
        "obl_doc_num": normalizar_numero(datos["obl_doc_num"]),
        "obl_fec_emi": str(datos["obl_fec_emi"]),
        "obl_fec_ven": str(datos["obl_fec_ven"]),
        "moneda": getattr(datos["moneda"], "pk", datos["moneda"]),
        "obl_imp": format(Decimal(str(datos["obl_imp"])), ".2f"),
        "obl_con": datos.get("obl_con", "").strip(),
        "referencias_compra": sorted(
            normalizar_referencias(referencias),
            key=lambda referencia: (referencia["ref_tip"], referencia["ref_ext"]),
        ),
    }
