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

