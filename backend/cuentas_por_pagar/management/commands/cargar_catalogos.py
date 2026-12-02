from django.core.management.base import BaseCommand
from django.db import transaction

from cuentas_por_pagar.exceptions import ProveedorDuplicadoError
from cuentas_por_pagar.models import Banco, MedioPago, Moneda, Proveedor, TipoComprobante
from cuentas_por_pagar.services import registrar_proveedor


TIPOS_COMPROBANTE = (
    ("01", "Factura", True),
    ("02", "Recibo por honorarios", True),
    ("03", "Boleta de venta", True),
    ("08", "Nota de débito", True),
    ("14", "Recibo por servicios públicos", False),
)
MONEDAS = (("PEN", "Sol peruano"), ("USD", "Dólar estadounidense"))
MEDIOS_PAGO = (("EFECTIVO", "Efectivo"), ("TRANSFERENCIA", "Transferencia bancaria"))
BANCOS = (
    ("BCP", "Banco de Crédito del Perú"),
    ("BBVA", "BBVA Perú"),
    ("INTERBANK", "Interbank"),
    ("SCOTIABANK", "Scotiabank Perú"),
)
PROVEEDORES_DEMO = (
    ("6", "20000000001", "Suministros Demo S.A.C."),
    ("1", "00000001", "Servicios Demo"),
)


class Command(BaseCommand):
    help = "Carga los catálogos base del módulo con opción de incluir proveedores de demostración."

    def add_arguments(self, parser):
        parser.add_argument("--con-proveedores-demo", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        for codigo, descripcion, requiere_serie in TIPOS_COMPROBANTE:
            TipoComprobante.objects.get_or_create(
                pk=codigo,
                defaults={
                    "doc_tip_des": descripcion, "doc_req_ser": requiere_serie, "doc_tip_est_reg": "A",
                },
            )
        for modelo, prefijo, registros in (
            (Moneda, "mon", MONEDAS),
            (MedioPago, "med", MEDIOS_PAGO),
            (Banco, "ban", BANCOS),
        ):
            for codigo, descripcion in registros:
                modelo.objects.get_or_create(
                    pk=codigo, defaults={f"{prefijo}_des": descripcion, f"{prefijo}_est_reg": "A"},
                )
        if options["con_proveedores_demo"]:
            for tipo, numero, nombre in PROVEEDORES_DEMO:
                if not Proveedor.objects.filter(prv_doc_tip=tipo, prv_doc_num=numero).exists():
                    try:
                        registrar_proveedor(datos={
                            "prv_doc_tip": tipo, "prv_doc_num": numero, "prv_nom": nombre, "prv_est_reg": "A",
                        })
                    except ProveedorDuplicadoError:
                        continue
        self.stdout.write(self.style.SUCCESS("Catálogos base cargados."))
