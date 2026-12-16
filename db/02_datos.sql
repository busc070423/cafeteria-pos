SET NAMES utf8mb4;
-- Datos de prueba
INSERT INTO categorias (nombre) VALUES
 ('Bebidas calientes'), ('Bebidas frías'), ('Alimentos'), ('Postres');

INSERT INTO productos (nombre, precio, stock, id_categoria) VALUES
 ('Café americano', 35.00, 50, 1),
 ('Capuchino', 48.00, 40, 1),
 ('Chocolate caliente', 45.00, 5, 1),
 ('Frappé de moka', 62.00, 30, 2),
 ('Limonada', 30.00, 8, 2),
 ('Sándwich de jamón', 65.00, 20, 3),
 ('Baguette de pollo', 80.00, 12, 3),
 ('Pastel de zanahoria', 55.00, 15, 4),
 ('Brownie', 40.00, 25, 4),
 ('Galleta de avena', 20.00, 60, 4);

INSERT INTO clientes (nombre, telefono, email) VALUES
 ('Ana López', '9535550101', 'ana@example.com'),
 ('Carlos Ruiz', '9535550102', 'carlos@example.com'),
 ('María Pérez', '9535550103', 'maria@example.com'),
 ('Luis Hernández', '9535550104', 'luis@example.com'),
 ('Sofía Martínez', '9535550105', 'sofia@example.com');

INSERT INTO pedidos (fecha, estado, id_cliente) VALUES
 (NOW() - INTERVAL 10 DAY, 'pagado', 1),
 (NOW() - INTERVAL 7 DAY,  'pagado', 2),
 (NOW() - INTERVAL 5 DAY,  'pagado', 1),
 (NOW() - INTERVAL 3 DAY,  'pagado', 3),
 (NOW() - INTERVAL 1 DAY,  'pagado', 2),
 (NOW(),                   'pendiente', 1);

INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_unitario) VALUES
 (1, 1, 2, 35.00), (1, 9, 1, 40.00),
 (2, 4, 1, 62.00), (2, 6, 1, 65.00),
 (3, 2, 2, 48.00), (3, 8, 1, 55.00),
 (4, 1, 1, 35.00), (4, 7, 2, 80.00),
 (5, 4, 2, 62.00), (5, 9, 2, 40.00),
 (6, 1, 1, 35.00), (6, 6, 1, 65.00);
-- Sin ventas: Chocolate caliente, Limonada y Galleta de avena
-- Sin pedidos: Luis Hernández y Sofía Martínez
