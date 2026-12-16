import os
import time
from typing import List, Optional

import pymysql
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pymysql.cursors import DictCursor

app = FastAPI(title="API Cafetería POS", version="1.0")


# ---------- Conexión ----------
def conectar():
    error = None
    for _ in range(20):  # reintenta mientras MySQL termina de arrancar
        try:
            return pymysql.connect(
                host=os.getenv("DB_HOST", "db"),
                user=os.getenv("DB_USER", "root"),
                password=os.getenv("DB_PASSWORD", "root"),
                database=os.getenv("DB_NAME", "cafeteria"),
                charset="utf8mb4",
                cursorclass=DictCursor,
            )
        except pymysql.err.OperationalError as e:
            error = e
            time.sleep(2)
    raise error


def consultar(sql, params=(), uno=False):
    con = conectar()
    try:
        with con.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone() if uno else cur.fetchall()
    finally:
        con.close()


def modificar(sql, params=()):
    con = conectar()
    try:
        with con.cursor() as cur:
            cur.execute(sql, params)
            con.commit()
            return {"filas_afectadas": cur.rowcount, "id": cur.lastrowid}
    except pymysql.err.IntegrityError as e:
        con.rollback()
        raise HTTPException(409, f"Violación de integridad: {e.args[1]}")
    finally:
        con.close()


# ---------- Modelos ----------
class ProductoIn(BaseModel):
    nombre: str
    precio: float = Field(ge=0)
    stock: int = Field(ge=0)
    id_categoria: int


class ClienteIn(BaseModel):
    nombre: str
    telefono: Optional[str] = None
    email: Optional[str] = None


class CategoriaIn(BaseModel):
    nombre: str


class ItemIn(BaseModel):
    id_producto: int
    cantidad: int = Field(gt=0)


class PedidoIn(BaseModel):
    id_cliente: int
    items: List[ItemIn]


class EstadoIn(BaseModel):
    estado: str


@app.get("/")
def raiz():
    return {"mensaje": "API Cafetería POS. Documentación en /docs"}


# ---------- Categorías ----------
@app.get("/categorias")
def listar_categorias():
    return consultar("SELECT * FROM categorias")


@app.post("/categorias", status_code=201)
def crear_categoria(c: CategoriaIn):
    return modificar("INSERT INTO categorias (nombre) VALUES (%s)", (c.nombre,))


# ---------- CRUD Productos ----------
@app.post("/productos", status_code=201)
def crear_producto(p: ProductoIn):
    return modificar(
        "INSERT INTO productos (nombre, precio, stock, id_categoria) VALUES (%s,%s,%s,%s)",
        (p.nombre, p.precio, p.stock, p.id_categoria),
    )


@app.get("/productos")
def listar_productos():
    return consultar("SELECT * FROM productos")


@app.get("/productos/{id_producto}")
def obtener_producto(id_producto: int):
    fila = consultar("SELECT * FROM productos WHERE id_producto=%s", (id_producto,), uno=True)
    if not fila:
        raise HTTPException(404, "Producto no encontrado")
    return fila


@app.put("/productos/{id_producto}")
def actualizar_producto(id_producto: int, p: ProductoIn):
    r = modificar(
        "UPDATE productos SET nombre=%s, precio=%s, stock=%s, id_categoria=%s WHERE id_producto=%s",
        (p.nombre, p.precio, p.stock, p.id_categoria, id_producto),
    )
    return r


@app.delete("/productos/{id_producto}")
def eliminar_producto(id_producto: int):
    return modificar("DELETE FROM productos WHERE id_producto=%s", (id_producto,))


# ---------- CRUD Clientes ----------
@app.post("/clientes", status_code=201)
def crear_cliente(c: ClienteIn):
    return modificar(
        "INSERT INTO clientes (nombre, telefono, email) VALUES (%s,%s,%s)",
        (c.nombre, c.telefono, c.email),
    )


@app.get("/clientes")
def listar_clientes():
    return consultar("SELECT * FROM clientes")


@app.get("/clientes/{id_cliente}")
def obtener_cliente(id_cliente: int):
    fila = consultar("SELECT * FROM clientes WHERE id_cliente=%s", (id_cliente,), uno=True)
    if not fila:
        raise HTTPException(404, "Cliente no encontrado")
    return fila


@app.put("/clientes/{id_cliente}")
def actualizar_cliente(id_cliente: int, c: ClienteIn):
    return modificar(
        "UPDATE clientes SET nombre=%s, telefono=%s, email=%s WHERE id_cliente=%s",
        (c.nombre, c.telefono, c.email, id_cliente),
    )


@app.delete("/clientes/{id_cliente}")
def eliminar_cliente(id_cliente: int):
    return modificar("DELETE FROM clientes WHERE id_cliente=%s", (id_cliente,))


# ---------- Pedidos ----------
@app.post("/pedidos", status_code=201)
def crear_pedido(p: PedidoIn):
    if not p.items:
        raise HTTPException(400, "El pedido debe tener al menos un producto")
    con = conectar()
    try:
        with con.cursor() as cur:
            cur.execute("INSERT INTO pedidos (id_cliente) VALUES (%s)", (p.id_cliente,))
            id_pedido = cur.lastrowid
            total = 0
            for it in p.items:
                cur.execute(
                    "SELECT precio, stock FROM productos WHERE id_producto=%s FOR UPDATE",
                    (it.id_producto,),
                )
                prod = cur.fetchone()
                if not prod:
                    raise HTTPException(404, f"Producto {it.id_producto} no existe")
                if prod["stock"] < it.cantidad:
                    raise HTTPException(409, f"Stock insuficiente del producto {it.id_producto}")
                cur.execute(
                    "INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_unitario) "
                    "VALUES (%s,%s,%s,%s)",
                    (id_pedido, it.id_producto, it.cantidad, prod["precio"]),
                )
                cur.execute(
                    "UPDATE productos SET stock = stock - %s WHERE id_producto=%s",
                    (it.cantidad, it.id_producto),
                )
                total += float(prod["precio"]) * it.cantidad
        con.commit()
        return {"id_pedido": id_pedido, "total": total}
    except pymysql.err.IntegrityError as e:
        con.rollback()
        raise HTTPException(409, f"Violación de integridad: {e.args[1]}")
    except HTTPException:
        con.rollback()
        raise
    finally:
        con.close()


@app.get("/pedidos")
def listar_pedidos():
    return consultar(
        "SELECT p.id_pedido, p.fecha, p.estado, cl.nombre AS cliente "
        "FROM pedidos p JOIN clientes cl ON cl.id_cliente = p.id_cliente ORDER BY p.fecha DESC"
    )


@app.get("/pedidos/{id_pedido}")
def obtener_pedido(id_pedido: int):
    pedido = consultar("SELECT * FROM pedidos WHERE id_pedido=%s", (id_pedido,), uno=True)
    if not pedido:
        raise HTTPException(404, "Pedido no encontrado")
    pedido["detalle"] = consultar(
        "SELECT pr.nombre, d.cantidad, d.precio_unitario, d.cantidad*d.precio_unitario AS subtotal "
        "FROM detalle_pedido d JOIN productos pr ON pr.id_producto = d.id_producto "
        "WHERE d.id_pedido=%s",
        (id_pedido,),
    )
    return pedido


@app.put("/pedidos/{id_pedido}/estado")
def actualizar_estado(id_pedido: int, e: EstadoIn):
    return modificar("UPDATE pedidos SET estado=%s WHERE id_pedido=%s", (e.estado, id_pedido))


@app.delete("/pedidos/{id_pedido}")
def eliminar_pedido(id_pedido: int):
    return modificar("DELETE FROM pedidos WHERE id_pedido=%s", (id_pedido,))


# ---------- 10 consultas clave ----------
CONSULTAS = {
    1: ("Productos con su categoría",
        "SELECT p.id_producto, p.nombre, p.precio, c.nombre AS categoria "
        "FROM productos p JOIN categorias c ON c.id_categoria = p.id_categoria "
        "ORDER BY c.nombre, p.nombre"),
    2: ("Productos con stock bajo (< 10)",
        "SELECT id_producto, nombre, stock FROM productos WHERE stock < 10 ORDER BY stock"),
    3: ("Total de cada pedido",
        "SELECT p.id_pedido, p.fecha, cl.nombre AS cliente, SUM(d.cantidad*d.precio_unitario) AS total "
        "FROM pedidos p JOIN clientes cl ON cl.id_cliente = p.id_cliente "
        "JOIN detalle_pedido d ON d.id_pedido = p.id_pedido "
        "GROUP BY p.id_pedido, p.fecha, cl.nombre ORDER BY p.id_pedido"),
    4: ("Los 5 productos más vendidos",
        "SELECT pr.nombre, SUM(d.cantidad) AS unidades_vendidas "
        "FROM detalle_pedido d JOIN productos pr ON pr.id_producto = d.id_producto "
        "GROUP BY pr.id_producto, pr.nombre ORDER BY unidades_vendidas DESC, pr.nombre LIMIT 5"),
    5: ("Ventas por categoría",
        "SELECT c.nombre AS categoria, SUM(d.cantidad*d.precio_unitario) AS ventas "
        "FROM detalle_pedido d JOIN productos pr ON pr.id_producto = d.id_producto "
        "JOIN categorias c ON c.id_categoria = pr.id_categoria "
        "GROUP BY c.id_categoria, c.nombre ORDER BY ventas DESC"),
    6: ("Pedidos de un cliente (parámetro id_cliente)",
        "SELECT p.id_pedido, p.fecha, p.estado, SUM(d.cantidad*d.precio_unitario) AS total "
        "FROM pedidos p JOIN detalle_pedido d ON d.id_pedido = p.id_pedido "
        "WHERE p.id_cliente = %s GROUP BY p.id_pedido, p.fecha, p.estado ORDER BY p.fecha DESC"),
    7: ("Clientes que nunca han hecho un pedido",
        "SELECT cl.id_cliente, cl.nombre FROM clientes cl "
        "LEFT JOIN pedidos p ON p.id_cliente = cl.id_cliente WHERE p.id_pedido IS NULL"),
    8: ("Ventas por día de los últimos 30 días",
        "SELECT DATE(p.fecha) AS dia, SUM(d.cantidad*d.precio_unitario) AS ventas "
        "FROM pedidos p JOIN detalle_pedido d ON d.id_pedido = p.id_pedido "
        "WHERE p.fecha >= NOW() - INTERVAL 30 DAY GROUP BY DATE(p.fecha) ORDER BY dia"),
    9: ("Ticket promedio por cliente",
        "SELECT cl.nombre, ROUND(AVG(t.total), 2) AS ticket_promedio FROM ("
        "SELECT p.id_pedido, p.id_cliente, SUM(d.cantidad*d.precio_unitario) AS total "
        "FROM pedidos p JOIN detalle_pedido d ON d.id_pedido = p.id_pedido "
        "GROUP BY p.id_pedido, p.id_cliente) t "
        "JOIN clientes cl ON cl.id_cliente = t.id_cliente "
        "GROUP BY cl.id_cliente, cl.nombre ORDER BY ticket_promedio DESC"),
    10: ("Productos que nunca se han vendido",
         "SELECT pr.id_producto, pr.nombre FROM productos pr "
         "LEFT JOIN detalle_pedido d ON d.id_producto = pr.id_producto WHERE d.id_detalle IS NULL"),
}


@app.get("/consultas/{n}")
def ejecutar_consulta(n: int, id_cliente: int = 1):
    if n not in CONSULTAS:
        raise HTTPException(404, "Las consultas van del 1 al 10")
    titulo, sql = CONSULTAS[n]
    params = (id_cliente,) if n == 6 else ()
    return {"consulta": n, "titulo": titulo, "resultado": consultar(sql, params)}
