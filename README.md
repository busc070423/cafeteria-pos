# Cafetería POS: Base de datos + API

Proyecto de base de datos relacional con una API REST para un punto de venta (POS) de una cafetería. Permite administrar productos, categorías y clientes, registrar pedidos con su detalle (descontando stock) y obtener reportes mediante 10 consultas SQL clave.

**Tecnologías:** MySQL 8, Python 3.12 con FastAPI, Docker y Docker Compose.

## Diagrama Entidad-Relación

```mermaid
erDiagram
    CATEGORIAS ||--o{ PRODUCTOS : "clasifica"
    CLIENTES ||--o{ PEDIDOS : "realiza"
    PEDIDOS ||--|{ DETALLE_PEDIDO : "contiene"
    PRODUCTOS ||--o{ DETALLE_PEDIDO : "aparece en"

    CATEGORIAS {
        int id_categoria PK
        varchar nombre
    }
    PRODUCTOS {
        int id_producto PK
        varchar nombre
        decimal precio
        int stock
        int id_categoria FK
    }
    CLIENTES {
        int id_cliente PK
        varchar nombre
        varchar telefono
        varchar email
    }
    PEDIDOS {
        int id_pedido PK
        datetime fecha
        varchar estado
        int id_cliente FK
    }
    DETALLE_PEDIDO {
        int id_detalle PK
        int id_pedido FK
        int id_producto FK
        int cantidad
        decimal precio_unitario
    }
```

### Relaciones y claves foráneas

| Tabla | Clave foránea | Referencia |
|---|---|---|
| `productos` | `id_categoria` | `categorias(id_categoria)` |
| `pedidos` | `id_cliente` | `clientes(id_cliente)` |
| `detalle_pedido` | `id_pedido` | `pedidos(id_pedido)`, con `ON DELETE CASCADE` |
| `detalle_pedido` | `id_producto` | `productos(id_producto)` |

`detalle_pedido` resuelve la relación muchos a muchos entre pedidos y productos, y guarda `precio_unitario` para conservar el precio al momento de la venta.

## Estructura del repositorio

```
cafeteria-pos/
├── docker-compose.yml
├── README.md
├── .gitignore
├── db/
│   ├── 01_schema.sql     # creación de tablas
│   ├── 02_datos.sql      # datos de prueba
│   └── consultas.sql     # las 10 consultas
├── api/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── main.py           # API con CRUD y consultas
└── docs/                 # capturas del proyecto
```

## Cómo ejecutarlo

Requisitos: Docker Desktop.

```bash
docker compose up --build
```

- API: http://localhost:8000
- Documentación interactiva (Swagger): http://localhost:8000/docs
- MySQL: `localhost:3306`, usuario `root`, contraseña `root`, base `cafeteria`

Para entrar a MySQL desde el contenedor:

```bash
docker compose exec db mysql -uroot -proot cafeteria
```

Para borrar todo y reiniciar con los datos de prueba:

```bash
docker compose down -v
```

## Capturas

### Documentación interactiva (Swagger)

![Documentación Swagger](docs/swagger.png)

### Ejemplo de consulta: los 5 productos más vendidos

![Resultado de la consulta 4](docs/consulta4.png)

## CRUD (endpoints)

| Recurso | Crear | Leer | Actualizar | Eliminar |
|---|---|---|---|---|
| Productos | `POST /productos` | `GET /productos`, `GET /productos/{id}` | `PUT /productos/{id}` | `DELETE /productos/{id}` |
| Clientes | `POST /clientes` | `GET /clientes`, `GET /clientes/{id}` | `PUT /clientes/{id}` | `DELETE /clientes/{id}` |
| Pedidos | `POST /pedidos` | `GET /pedidos`, `GET /pedidos/{id}` | `PUT /pedidos/{id}/estado` | `DELETE /pedidos/{id}` |
| Categorías | `POST /categorias` | `GET /categorias` | | |

Ejemplo para crear un pedido (descuenta stock y toma el precio vigente del producto):

```json
POST /pedidos
{
  "id_cliente": 1,
  "items": [
    {"id_producto": 1, "cantidad": 2},
    {"id_producto": 9, "cantidad": 1}
  ]
}
```

Si el stock no alcanza, el pedido se rechaza con error 409 y no se guarda nada (el proceso es una transacción). Si se intenta borrar un producto que ya tiene ventas, la clave foránea lo impide.

## Las 10 consultas clave

Todas están en `db/consultas.sql` y se pueden ejecutar desde la API con `GET /consultas/{n}`. Los resultados mostrados corresponden a los datos de prueba iniciales.

### 1. Productos con su categoría

Lista cada producto con el nombre de su categoría. Sirve para armar el menú. Usa `JOIN` entre `productos` y `categorias`.

```sql
SELECT p.id_producto, p.nombre, p.precio, c.nombre AS categoria
FROM productos p JOIN categorias c ON c.id_categoria = p.id_categoria
ORDER BY c.nombre, p.nombre;
```

### 2. Productos con stock bajo

Muestra los productos con menos de 10 unidades, útil para saber qué reabastecer. Usa `WHERE stock < 10`.

```sql
SELECT id_producto, nombre, stock FROM productos WHERE stock < 10 ORDER BY stock;
```

| id_producto | nombre | stock |
|---|---|---|
| 3 | Chocolate caliente | 5 |
| 5 | Limonada | 8 |

### 3. Total de cada pedido

Calcula cuánto suma cada pedido (`cantidad × precio_unitario`) junto con el cliente y la fecha. Usa `JOIN` de tres tablas, `SUM` y `GROUP BY`.

```sql
SELECT p.id_pedido, p.fecha, cl.nombre AS cliente,
       SUM(d.cantidad * d.precio_unitario) AS total
FROM pedidos p
JOIN clientes cl ON cl.id_cliente = p.id_cliente
JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
GROUP BY p.id_pedido, p.fecha, cl.nombre
ORDER BY p.id_pedido;
```

Con los datos de prueba, los totales de los pedidos 1 a 6 son 110, 127, 151, 195, 204 y 100.

### 4. Los 5 productos más vendidos

Suma las unidades vendidas por producto y toma las 5 mayores. Usa `SUM`, `ORDER BY ... DESC` y `LIMIT 5`. El segundo criterio de orden (`pr.nombre`) hace que los empates siempre den el mismo resultado.

```sql
SELECT pr.nombre, SUM(d.cantidad) AS unidades_vendidas
FROM detalle_pedido d JOIN productos pr ON pr.id_producto = d.id_producto
GROUP BY pr.id_producto, pr.nombre
ORDER BY unidades_vendidas DESC, pr.nombre
LIMIT 5;
```

| nombre | unidades_vendidas |
|---|---|
| Café americano | 4 |
| Brownie | 3 |
| Frappé de moka | 3 |
| Baguette de pollo | 2 |
| Capuchino | 2 |

### 5. Ventas por categoría

Indica cuánto dinero generó cada categoría (bebidas, alimentos, postres). Usa `JOIN` de tres tablas y `GROUP BY`.

```sql
SELECT c.nombre AS categoria, SUM(d.cantidad * d.precio_unitario) AS ventas
FROM detalle_pedido d
JOIN productos pr ON pr.id_producto = d.id_producto
JOIN categorias c ON c.id_categoria = pr.id_categoria
GROUP BY c.id_categoria, c.nombre
ORDER BY ventas DESC;
```

| categoria | ventas |
|---|---|
| Alimentos | 290.00 |
| Bebidas calientes | 236.00 |
| Bebidas frías | 186.00 |
| Postres | 175.00 |

### 6. Pedidos de un cliente

Muestra el historial de pedidos de un cliente con su total. Es parametrizada (`?id_cliente=1` en la API) y usa `WHERE` con `GROUP BY`. En el ejemplo se consulta el cliente 1.

```sql
SELECT p.id_pedido, p.fecha, p.estado, SUM(d.cantidad * d.precio_unitario) AS total
FROM pedidos p JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
WHERE p.id_cliente = 1
GROUP BY p.id_pedido, p.fecha, p.estado
ORDER BY p.fecha DESC;
```

### 7. Clientes que nunca han hecho un pedido

Encuentra clientes registrados sin compras, útil para promociones. Usa `LEFT JOIN` con `IS NULL`.

```sql
SELECT cl.id_cliente, cl.nombre
FROM clientes cl LEFT JOIN pedidos p ON p.id_cliente = cl.id_cliente
WHERE p.id_pedido IS NULL;
```

| id_cliente | nombre |
|---|---|
| 4 | Luis Hernández |
| 5 | Sofía Martínez |

### 8. Ventas por día de los últimos 30 días

Reporta cuánto se vendió cada día reciente. Usa `DATE()`, `NOW() - INTERVAL 30 DAY` y `GROUP BY`.

```sql
SELECT DATE(p.fecha) AS dia, SUM(d.cantidad * d.precio_unitario) AS ventas
FROM pedidos p JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
WHERE p.fecha >= NOW() - INTERVAL 30 DAY
GROUP BY DATE(p.fecha)
ORDER BY dia;
```

Las fechas de los datos de prueba se generan en relación con el momento en que se crea la base, por lo que siempre caen dentro de esta ventana.

### 9. Ticket promedio por cliente

Calcula cuánto gasta en promedio cada cliente por pedido. Usa una subconsulta que obtiene el total por pedido y después `AVG`.

```sql
SELECT cl.nombre, ROUND(AVG(t.total), 2) AS ticket_promedio
FROM (
  SELECT p.id_pedido, p.id_cliente, SUM(d.cantidad * d.precio_unitario) AS total
  FROM pedidos p JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
  GROUP BY p.id_pedido, p.id_cliente
) t JOIN clientes cl ON cl.id_cliente = t.id_cliente
GROUP BY cl.id_cliente, cl.nombre
ORDER BY ticket_promedio DESC;
```

| nombre | ticket_promedio |
|---|---|
| María Pérez | 195.00 |
| Carlos Ruiz | 165.50 |
| Ana López | 120.33 |

### 10. Productos que nunca se han vendido

Detecta productos sin ventas, candidatos a promoción o retiro. Usa `LEFT JOIN` con `IS NULL`.

```sql
SELECT pr.id_producto, pr.nombre
FROM productos pr LEFT JOIN detalle_pedido d ON d.id_producto = pr.id_producto
WHERE d.id_detalle IS NULL;
```

| id_producto | nombre |
|---|---|
| 3 | Chocolate caliente |
| 5 | Limonada |
| 10 | Galleta de avena |

## Autor

Cesar Emilio Bruciaga Salinas, Ingeniería en Computación, Universidad Tecnológica de la Mixteca.
