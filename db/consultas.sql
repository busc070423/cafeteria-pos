-- 1. Productos con su categoría
SELECT p.id_producto, p.nombre, p.precio, c.nombre AS categoria
FROM productos p JOIN categorias c ON c.id_categoria = p.id_categoria
ORDER BY c.nombre, p.nombre;

-- 2. Productos con stock bajo (menos de 10)
SELECT id_producto, nombre, stock FROM productos WHERE stock < 10 ORDER BY stock;

-- 3. Total de cada pedido
SELECT p.id_pedido, p.fecha, cl.nombre AS cliente,
       SUM(d.cantidad * d.precio_unitario) AS total
FROM pedidos p
JOIN clientes cl ON cl.id_cliente = p.id_cliente
JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
GROUP BY p.id_pedido, p.fecha, cl.nombre
ORDER BY p.id_pedido;

-- 4. Los 5 productos más vendidos
SELECT pr.nombre, SUM(d.cantidad) AS unidades_vendidas
FROM detalle_pedido d JOIN productos pr ON pr.id_producto = d.id_producto
GROUP BY pr.id_producto, pr.nombre
ORDER BY unidades_vendidas DESC, pr.nombre
LIMIT 5;

-- 5. Ventas por categoría
SELECT c.nombre AS categoria, SUM(d.cantidad * d.precio_unitario) AS ventas
FROM detalle_pedido d
JOIN productos pr ON pr.id_producto = d.id_producto
JOIN categorias c ON c.id_categoria = pr.id_categoria
GROUP BY c.id_categoria, c.nombre
ORDER BY ventas DESC;

-- 6. Pedidos de un cliente (ejemplo: cliente 1)
SELECT p.id_pedido, p.fecha, p.estado, SUM(d.cantidad * d.precio_unitario) AS total
FROM pedidos p JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
WHERE p.id_cliente = 1
GROUP BY p.id_pedido, p.fecha, p.estado
ORDER BY p.fecha DESC;

-- 7. Clientes que nunca han hecho un pedido
SELECT cl.id_cliente, cl.nombre
FROM clientes cl LEFT JOIN pedidos p ON p.id_cliente = cl.id_cliente
WHERE p.id_pedido IS NULL;

-- 8. Ventas por día de los últimos 30 días
SELECT DATE(p.fecha) AS dia, SUM(d.cantidad * d.precio_unitario) AS ventas
FROM pedidos p JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
WHERE p.fecha >= NOW() - INTERVAL 30 DAY
GROUP BY DATE(p.fecha)
ORDER BY dia;

-- 9. Ticket promedio por cliente
SELECT cl.nombre, ROUND(AVG(t.total), 2) AS ticket_promedio
FROM (
  SELECT p.id_pedido, p.id_cliente, SUM(d.cantidad * d.precio_unitario) AS total
  FROM pedidos p JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
  GROUP BY p.id_pedido, p.id_cliente
) t JOIN clientes cl ON cl.id_cliente = t.id_cliente
GROUP BY cl.id_cliente, cl.nombre
ORDER BY ticket_promedio DESC;

-- 10. Productos que nunca se han vendido
SELECT pr.id_producto, pr.nombre
FROM productos pr LEFT JOIN detalle_pedido d ON d.id_producto = pr.id_producto
WHERE d.id_detalle IS NULL;
