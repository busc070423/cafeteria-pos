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

Claves foráneas: `productos.id_categoria → categorias`, `pedidos.id_cliente → clientes`, `detalle_pedido.id_pedido → pedidos` (con `ON DELETE CASCADE`) y `detalle_pedido.id_producto → productos`.

`detalle_pedido` resuelve la relación muchos a muchos entre pedidos y productos, y guarda `precio_unitario` para conservar el precio al momento de la venta.

## Estructura del repositorio

```
cafeteria-pos/
├── docker-compose.yml
├── README.md
├── db/
│   ├── 01_schema.sql     # creación de tablas
│   ├── 02_datos.sql      # datos de prueba
│   └── consultas.sql     # las 10 consultas
└── api/
    ├── Dockerfile
    ├── requirements.txt
    └── main.py           # API con CRUD y consultas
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

## Las 10 consultas clave

Todas están en `db/consultas.sql` y se pueden ejecutar desde la API con `GET /consultas/{n}`.

1. **Productos con su categoría.** Lista cada producto con el nombre de su categoría. Usa `JOIN` entre `productos` y `categorias`.
2. **Productos con stock bajo.** Muestra los productos con menos de 10 unidades, útil para saber qué reabastecer. Usa `WHERE stock < 10`.
3. **Total de cada pedido.** Calcula cuánto suma cada pedido (`cantidad × precio_unitario`) junto con el cliente y la fecha. Usa `JOIN` de tres tablas, `SUM` y `GROUP BY`.
4. **Los 5 productos más vendidos.** Suma las unidades vendidas por producto y toma las 5 mayores. Usa `SUM`, `ORDER BY ... DESC` y `LIMIT 5`.
5. **Ventas por categoría.** Indica cuánto dinero generó cada categoría (bebidas, alimentos, postres). Usa `JOIN` de tres tablas y `GROUP BY`.
6. **Pedidos de un cliente.** Muestra el historial de pedidos de un cliente con su total. Es parametrizada (`?id_cliente=1`) y usa `WHERE` con `GROUP BY`.
7. **Clientes que nunca han hecho un pedido.** Encuentra clientes registrados sin compras, útil para promociones. Usa `LEFT JOIN` con `IS NULL`.
8. **Ventas por día de los últimos 30 días.** Reporta cuánto se vendió cada día reciente. Usa `DATE()`, `NOW() - INTERVAL 30 DAY` y `GROUP BY`.
9. **Ticket promedio por cliente.** Calcula cuánto gasta en promedio cada cliente por pedido. Usa una subconsulta que obtiene el total por pedido y después `AVG`.
10. **Productos que nunca se han vendido.** Detecta productos sin ventas, candidatos a promoción o retiro. Usa `LEFT JOIN` con `IS NULL`.

## Autor

Cesar Emilio Bruciaga Salinas, Universidad Tecnológica de la Mixteca.
