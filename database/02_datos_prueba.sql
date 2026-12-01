-- Datos reproducibles de prueba para Cuentas por Pagar (T-08 / #9).
-- Ejecutar únicamente sobre una base de datos de pruebas con migraciones aplicadas.
-- No contiene credenciales ni datos reales de personas o empresas.

BEGIN;

-- 1. Catálogo de tipos de comprobante (SUNAT Tabla 10)
INSERT INTO f1z_tipo_comprobante (doc_tip_cod, doc_tip_des, doc_req_ser, doc_tip_est_reg)
VALUES
    ('01', 'Factura', TRUE, 'A'),
    ('02', 'Recibo por Honorarios', TRUE, 'A'),
    ('03', 'Boleta de Venta', TRUE, 'A'),
    ('08', 'Nota de Débito', TRUE, 'A'),
    ('14', 'Recibo por Servicios Públicos', FALSE, 'A'),
    ('99', 'Documento Referencial Inactivo', TRUE, 'I')
ON CONFLICT (doc_tip_cod) DO NOTHING;

-- 2. Catálogo de monedas (SUNAT Tabla 4)
INSERT INTO f1z_moneda (mon_cod, mon_des, mon_est_reg)
VALUES
    ('PEN', 'Sol peruano', 'A'),
    ('USD', 'Dólar estadounidense', 'A'),
    ('EUR', 'Euro (inactivo en HU-01)', 'I')
ON CONFLICT (mon_cod) DO NOTHING;

-- 3. Catálogo de medios de pago (SUNAT Tabla 1 - preparados para incremento posterior)
INSERT INTO f1z_medio_pago (med_cod, med_des, med_est_reg)
VALUES
    ('EFECTIVO', 'Efectivo', 'A'),
    ('TRANSFERENCIA', 'Transferencia bancaria', 'A')
ON CONFLICT (med_cod) DO NOTHING;

-- 4. Catálogo de bancos referenciales (SUNAT Tabla 3 - preparados para incremento posterior)
INSERT INTO f1z_banco (ban_cod, ban_des, ban_est_reg)
VALUES
    ('BCP', 'Banco de Crédito del Perú', 'A'),
    ('BBVA', 'BBVA Perú', 'A'),
    ('INTERBANK', 'Banco Internacional del Perú', 'A'),
    ('SCOTIABANK', 'Scotiabank Perú', 'A')
ON CONFLICT (ban_cod) DO NOTHING;

-- 5. Maestro local de proveedores ficticios de prueba
INSERT INTO f1m_proveedor (prv_cod, prv_doc_tip, prv_doc_num, prv_nom, prv_est_reg)
VALUES
    ('PRV-001', '6', '20900123451', 'Distribuidora del Sur S.A.C.', 'A'),
    ('PRV-002', '6', '20900234562', 'Tecnología Andina S.R.L.', 'A'),
    ('PRV-003', '6', '20900345673', 'Papelería San Francisco S.A.C.', 'A'),
    ('PRV-004', '6', '20900456784', 'Servicios Integrales Arequipa S.A.C.', 'A'),
    ('PRV-005', '6', '20900567895', 'Equipamiento del Pacífico S.A.', 'A'),
    ('PRV-006', '1', '40123456', 'Consultoría Técnica Prueba (Inactivo)', 'I')
ON CONFLICT (prv_cod) DO NOTHING;

-- 6. Obligaciones de prueba (vigentes, vencida, USD y anulada)
INSERT INTO f1t_obligacion (
    obl_cod, obl_sol_cod, prv_cod, doc_tip_cod, obl_doc_ser, obl_doc_num,
    obl_fec_emi, obl_fec_ven, mon_cod, obl_imp, obl_con,
    obl_est, obl_anu_mot, obl_anu_ins, obl_anu_act,
    obl_reg_ins, obl_reg_act
)
VALUES
    (
        'OBL-2026-0001', 'seed-sol-0001', 'PRV-001', '01', 'F001', '00001248',
        '2026-11-15', '2026-12-20', 'PEN', 12450.00, 'Materiales de oficina para unidades académicas',
        'REGISTRADA', '', NULL, '',
        TIMESTAMPTZ '2026-11-15 10:00:00-05:00', 'operador.cxp'
    ),
    (
        'OBL-2026-0002', 'seed-sol-0002', 'PRV-002', '01', 'F002', '00000856',
        '2026-11-18', '2026-12-28', 'PEN', 8750.00, 'Licencias anuales de software de gestión',
        'REGISTRADA', '', NULL, '',
        TIMESTAMPTZ '2026-11-18 11:30:00-05:00', 'operador.cxp'
    ),
    (
        'OBL-2026-0003', 'seed-sol-0003', 'PRV-004', '01', 'E001', '00000189',
        '2026-10-12', '2026-10-30', 'PEN', 5800.00, 'Mantenimiento preventivo de infraestructura',
        'REGISTRADA', '', NULL, '',
        TIMESTAMPTZ '2026-10-12 09:15:00-05:00', 'operador.cxp'
    ),
    (
        'OBL-2026-0004', 'seed-sol-0004', 'PRV-005', '01', 'F003', '00000672',
        '2026-11-20', '2026-12-30', 'USD', 4200.00, 'Equipos de cómputo para laboratorio',
        'REGISTRADA', '', NULL, '',
        TIMESTAMPTZ '2026-11-20 15:45:00-05:00', 'operador.cxp'
    ),
    (
        'OBL-2026-0005', 'seed-sol-0005', 'PRV-003', '14', '', '00099120',
        '2026-11-22', '2026-12-18', 'PEN', 640.50, 'Servicio eléctrico sede académica',
        'REGISTRADA', '', NULL, '',
        TIMESTAMPTZ '2026-11-22 14:20:00-05:00', 'operador.cxp'
    ),
    (
        'OBL-2026-0006', 'seed-sol-0006', 'PRV-002', '01', 'F002', '00000812',
        '2026-11-05', '2026-12-05', 'PEN', 6400.00, 'Registro duplicado por error de digitación en comprobante',
        'ANULADA', 'Comprobante ingresado con número erróneo; se emitirá registro corregido.', TIMESTAMPTZ '2026-11-06 16:00:00-05:00', 'supervisor.cxp',
        TIMESTAMPTZ '2026-11-05 16:10:00-05:00', 'operador.cxp'
    )
ON CONFLICT (obl_cod) DO NOTHING;

-- 7. Referencias externas simuladas hacia Compras
INSERT INTO f1t_ref_compra (obl_cod, ref_tip, ref_ext)
VALUES
    ('OBL-2026-0001', 'OC', 'OC-2026-0142'),
    ('OBL-2026-0004', 'OC', 'OC-2026-0210')
ON CONFLICT (obl_cod, ref_tip, ref_ext) DO NOTHING;

COMMIT;
