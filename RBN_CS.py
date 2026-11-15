#Copyright 2026 Evaristo Velasquez
#
#Licensed under the Apache License, Version 2.0 (the "License");
#you may not use this file except in compliance with the License.
#You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
#Unless required by applicable law or agreed to in writing, software
#distributed under the License is distributed on an "AS IS" BASIS,
#WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#See the License for the specific language governing permissions and
#limitations under the License.



import os
import shutil
import json
from datetime import datetime
import socket
import threading
import mimetypes
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
from http.server import BaseHTTPRequestHandler, HTTPServer

pdk="""[@-nombre-clave-numero] = pedir registro
[%]                     = llamar
[%-texto@nombre]        = embiar mensaje
[%n-texto@nombre]       = embiar notisia
[#]                     = pedir notisias
[$]                     = ver almasenes
[$c-almasen]            = pedir catalogo
[$k-producto.name]      = pedir accion de compra
+--+
...
->:"""
###
def obtener_ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip
#--------------------------------------------------------------
# ELEMENTOS DE PRUEBA DEL SERVIDOR HTTP (galeria + votos por IP)
# Esto solo alimenta las rutas /api/* que consume RBN.html para
# probar el funsionamiento del servidor. No afecta el resto del
# programa (contratos, chat, almasenes, etc).
#--------------------------------------------------------------
MAX_TOKENS = 9
VOTES_FILE = "votes.json"
votes_lock = threading.Lock()

RAW_ITEMS = [
    {"id": 1, "url": "https://picsum.photos/seed/mountain/1200/900"},
    {"id": 2, "url": "https://picsum.photos/seed/city/1200/900"},
    {"id": 3, "url": "https://picsum.photos/seed/forest/1200/900"},
    {"id": 4, "url": "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4"},
    {"id": 5, "url": "https://interactive-examples.mdn.mozilla.net/media/cc0-audio/t-rex-roar.mp3"},
    {"id": 6, "url": "/home/JAdlL/nupp/Homy/TF-SS-YNN.PDF"},
    {"id": 7, "url": "/home/JAdlL/nupp/minti-viti/TV/Hilda/Hilda y El Rey de la Montaña.mp4"},
    # Ejemplos con archibos LOCALES: basta con poner la ruta del archibo
    # (relativa a donde se ejecuta el script, o absoluta). No hace falta
    # anteponer "http" ni nada mas: el servidor detecta que es local.
    {"id": 8, "url": "/home/JAdlL/IDEAS/lienso/posterrre.png"},
    {"id": 9, "url": "/home/JAdlL/nupp/minti-viti/TV/Dune(2021).mp4"},
    {"id": 10, "url": "/home/JAdlL/nupp/Music/Dijiste que no me levantaría si caía Cuarteto De Nos - Fallaste Nostradamus Letra c!Quackity.mp3"},
    {"id": 11, "url": "/home/JAdlL/IDEAS/lienso/0.png"},
    {"id": 12, "url": "/home/JAdlL/nupp/minti-viti/TV/Viaje_De_Chihiro_2001_720p.mp4"},
]

EXTENSION_MAP = {
    "image": {"jpg", "jpeg", "png", "gif", "webp", "bmp", "svg", "avif", "tiff"},
    "video": {"mp4", "webm", "ogv", "mov", "avi", "mkv", "m4v"},
    "audio": {"mp3", "wav", "ogg", "flac", "aac", "m4a", "wma"},
    "document": {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "csv", "rtf"},
}

TIPO_LABEL = {"image": "Imagen", "video": "Video", "audio": "Audio", "document": "Documento"}

def get_extension(path_or_url):
    if not path_or_url:
        return ""
    clean = path_or_url.split("?")[0].split("#")[0]
    if "." not in clean:
        return ""
    return clean.rsplit(".", 1)[-1].lower()

def extension_a_tipo(ext):
    for type_name, extensions in EXTENSION_MAP.items():
        if ext in extensions:
            return type_name
    return None

def mime_a_tipo(content_type):
    if not content_type:
        return None
    principal = content_type.split("/")[0].strip().lower()
    if principal in ("image", "video", "audio"):
        return principal
    return "document"

def format_size(num_bytes):
    if num_bytes is None:
        return "tamaño no disponible"
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.1f} MB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:.0f} KB"
    return f"{num_bytes} B"

def nombre_es_real(segmento):
    """Considera que un segmento de la URL es un nombre de archibo real
    si trae una extension conocida (no un id numerico de una API, etc.)."""
    ext = get_extension(segmento)
    return bool(ext) and (extension_a_tipo(ext) is not None or len(ext) <= 4)

def titulo_desde_nombre(nombre_sin_ext):
    limpio = nombre_sin_ext.replace("-", " ").replace("_", " ").strip()
    return limpio.title() if limpio else "Archivo sin nombre"

def es_url_remota(direccion):
    return direccion.startswith("http://") or direccion.startswith("https://")

def analizar_archibo_remoto(item):
    """Analiza un archibo servido por otro servidor (http/https) usando
    una peticion HEAD para obtener su formato y peso reales."""
    url = item["url"]
    ruta = urlparse(url).path
    segmento = os.path.basename(ruta.rstrip("/")) or f"archivo-{item['id']}"

    ext = get_extension(segmento)
    content_type = ""
    size_bytes = None

    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "RBN/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            content_type = resp.headers.get("Content-Type", "").split(";")[0].strip()
            length = resp.headers.get("Content-Length")
            if length and length.isdigit():
                size_bytes = int(length)
    except Exception:
        pass

    tipo = extension_a_tipo(ext) or mime_a_tipo(content_type) or "document"

    if not ext:
        adivinada = mimetypes.guess_extension(content_type) if content_type else None
        ext = adivinada.lstrip(".").lower() if adivinada else "bin"

    if nombre_es_real(segmento):
        filename = segmento
        base_titulo = segmento.rsplit(".", 1)[0]
    else:
        filename = f"archivo-{item['id']}.{ext}"
        base_titulo = f"archivo {item['id']}"

    thumb = url if tipo == "image" else ""

    return armar_entrada(item["id"], url, filename, tipo, ext, size_bytes, base_titulo, thumb)

def analizar_archibo_local(item):
    """Analiza un archibo que vive en el propio disco (ruta relativa o
    absoluta). No usa red: lee tamaño y extension directo del sistema
    de archibos. Se sirve despues a traves de la ruta /media/<nombre>
    porque el navegador no puede acceder a rutas locales directamente."""
    ruta_local = item["url"]
    nombre_archivo = os.path.basename(ruta_local.replace("\\", "/")) or f"archivo-{item['id']}"
    ext = get_extension(nombre_archivo)

    size_bytes = os.path.getsize(ruta_local) if os.path.exists(ruta_local) else None
    content_type = mimetypes.guess_type(nombre_archivo)[0] if not ext else None
    tipo = extension_a_tipo(ext) or mime_a_tipo(content_type) or "document"

    if not ext:
        adivinada = mimetypes.guess_extension(content_type) if content_type else None
        ext = adivinada.lstrip(".").lower() if adivinada else "bin"

    base_titulo = nombre_archivo.rsplit(".", 1)[0]
    url_publica = f"/media/{nombre_archivo}"
    thumb = url_publica if tipo == "image" else ""

    entrada = armar_entrada(item["id"], url_publica, nombre_archivo, tipo, ext, size_bytes, base_titulo, thumb)
    entrada["_local_path"] = ruta_local  # solo para uso interno del servidor, no se expone en la API
    return entrada

def armar_entrada(item_id, url_publica, filename, tipo, ext, size_bytes, base_titulo, thumb):
    title = titulo_desde_nombre(base_titulo)
    meta = f"{ext.upper()} · {format_size(size_bytes)}"
    desc = (f"{TIPO_LABEL.get(tipo, 'Archivo')} detectado automáticamente al iniciar el "
            f"servidor. Formato: {ext.upper()} · Tamaño: {format_size(size_bytes)}.")
    return {
        "id": item_id,
        "url": url_publica,
        "filename": filename,
        "type": tipo,
        "meta": meta,
        "title": title,
        "desc": desc,
        "thumb": thumb,
    }

def analizar_archibo(item):
    """A partir de solo el 'id' y la 'url' (local o remota), analiza el
    archibo real para obtener TODOS los demas datos: filename, tipo,
    meta (formato/peso), titulo, descripcion y miniatura. Nada de esto
    se escribe a mano en el catalogo."""
    if es_url_remota(item["url"]):
        return analizar_archibo_remoto(item)
    return analizar_archibo_local(item)

ITEMS = []
with ThreadPoolExecutor(max_workers=8) as _pool:
    ITEMS = list(_pool.map(analizar_archibo, RAW_ITEMS))
ITEMS_BY_ID = {str(_it["id"]): _it for _it in ITEMS}

# Mapa nombre-de-archivo -> ruta local, para poder servir los archibos
# locales a traves de la ruta /media/<nombre> (el navegador no puede
# acceder a rutas del disco directamente).
ARCHIVOS_LOCALES = {
    _it["filename"]: _it["_local_path"]
    for _it in ITEMS
    if "_local_path" in _it
}


def load_votes():
    if os.path.exists(VOTES_FILE):
        try:
            with open(VOTES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}

def save_votes(votes):
    tmp_path = VOTES_FILE + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(votes, f, ensure_ascii=False, indent=4)
    os.replace(tmp_path, VOTES_FILE)

VOTES = load_votes()

def aggregate_counts():
    likes = {}
    dislikes = {}
    for user_votes in VOTES.values():
        for item_id, vote_type in user_votes.items():
            if vote_type == "like":
                likes[item_id] = likes.get(item_id, 0) + 1
            elif vote_type == "dislike":
                dislikes[item_id] = dislikes.get(item_id, 0) + 1
    return likes, dislikes

def items_payload():
    likes, dislikes = aggregate_counts()
    payload = []
    for it in ITEMS:
        item_id = str(it["id"])
        # se filtran los campos internos (los que empiezan con "_", como
        # _local_path) para no exponer rutas del disco del servidor
        entry = {k: v for k, v in it.items() if not k.startswith("_")}
        entry["likes"] = likes.get(item_id, 0)
        entry["dislikes"] = dislikes.get(item_id, 0)
        payload.append(entry)
    return payload

def voted_items_payload(user_votes):
    result = []
    for item_id, vote_type in user_votes.items():
        item = ITEMS_BY_ID.get(item_id)
        if not item:
            continue
        result.append({"id": item["id"], "title": item["title"], "type": item["type"], "vote": vote_type})
    return result


class MiHandler(BaseHTTPRequestHandler):
    def _send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None

    def _get_client_ip(self):
        forwarded = self.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return self.client_address[0]

    def _serve_media(self, nombre_archivo):
        """Sirve un archibo LOCAL registrado en el catalogo a traves de
        /media/<nombre>. Soporta Range para que audio/video puedan
        adelantar/atrasar sin descargar todo el archibo de una vez."""
        ruta_local = ARCHIVOS_LOCALES.get(nombre_archivo)
        if not ruta_local or not os.path.exists(ruta_local):
            self._send_json(404, {"error": "Archivo local no encontrado"})
            return

        content_type = mimetypes.guess_type(nombre_archivo)[0] or "application/octet-stream"
        tam_total = os.path.getsize(ruta_local)
        rango = self.headers.get("Range")

        if rango:
            try:
                _, valores = rango.split("=")
                ini_str, fin_str = valores.split("-")
                inicio = int(ini_str) if ini_str else 0
                fin = int(fin_str) if fin_str else tam_total - 1
                fin = min(fin, tam_total - 1)
                largo = fin - inicio + 1
                with open(ruta_local, "rb") as f:
                    f.seek(inicio)
                    datos = f.read(largo)
                self.send_response(206)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Range", f"bytes {inicio}-{fin}/{tam_total}")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(largo))
                self.end_headers()
                self.wfile.write(datos)
                return
            except Exception:
                pass  # si el rango viene mal formado, se envia el archibo completo

        with open(ruta_local, "rb") as f:
            datos = f.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(tam_total))
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        ruta = urlparse(self.path).path

        if ruta == "/api/items":
            self._send_json(200, {"items": items_payload(), "max_tokens": MAX_TOKENS})
            return

        if ruta == "/api/mystate":
            ip = self._get_client_ip()
            with votes_lock:
                user_votes = VOTES.get(ip, {})
                self._send_json(200, {
                    "ip": ip,
                    "max_tokens": MAX_TOKENS,
                    "tokens_used": len(user_votes),
                    "tokens_remaining": MAX_TOKENS - len(user_votes),
                    "votes": user_votes,
                })
            return

        if ruta.startswith("/media/"):
            nombre_archivo = os.path.basename(ruta[len("/media/"):])
            self._serve_media(nombre_archivo)
            return

        try:
            with open("RBN.html", "r", encoding="utf-8") as archivo:
                contenido = archivo.read()
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(contenido.encode("utf-8"))
        except FileNotFoundError:
            self.send_response(404)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("<h1>Error 404: index.html no encontrado</h1>".encode("utf-8"))

    def do_POST(self):
        ruta = urlparse(self.path).path
        ip = self._get_client_ip()

        if ruta == "/api/vote":
            body = self._read_json_body()
            if body is None:
                self._send_json(400, {"error": "JSON inválido"})
                return
            item_id = str(body.get("item_id", ""))
            vote_type = body.get("type")
            if item_id not in ITEMS_BY_ID or vote_type not in ("like", "dislike"):
                self._send_json(400, {"error": "Datos de voto inválidos"})
                return
            with votes_lock:
                user_votes = VOTES.setdefault(ip, {})
                if item_id in user_votes:
                    user_votes[item_id] = vote_type
                    save_votes(VOTES)
                    self._send_json(200, {
                        "status": "updated",
                        "tokens_remaining": MAX_TOKENS - len(user_votes),
                        "votes": user_votes,
                    })
                    return
                if len(user_votes) >= MAX_TOKENS:
                    self._send_json(409, {
                        "status": "no_tokens",
                        "message": "Ya usaste tus 9 tokens. Libera uno para poder votar este elemento.",
                        "voted_items": voted_items_payload(user_votes),
                    })
                    return
                user_votes[item_id] = vote_type
                save_votes(VOTES)
                self._send_json(200, {
                    "status": "created",
                    "tokens_remaining": MAX_TOKENS - len(user_votes),
                    "votes": user_votes,
                })
            return

        if ruta == "/api/unvote":
            body = self._read_json_body()
            if body is None:
                self._send_json(400, {"error": "JSON inválido"})
                return
            item_id = str(body.get("item_id", ""))
            with votes_lock:
                user_votes = VOTES.setdefault(ip, {})
                if item_id in user_votes:
                    del user_votes[item_id]
                    save_votes(VOTES)
                self._send_json(200, {
                    "status": "removed",
                    "tokens_remaining": MAX_TOKENS - len(user_votes),
                    "votes": user_votes,
                })
            return

        self._send_json(404, {"error": "Ruta no encontrada"})
def cmal(p,i): #comersio de almasenes
    shutil.rmtree(i+"/ktm")
    os.mkdir(i+"/ktm")
    rp="..."
    if   p.split("->:")[1].replace("\n","")=="$":
        m="";nou=0
        for e in tlo["alms"]:
            ruta = e.split(":")[0]
            archivos = [f for f in os.listdir(ruta) if os.path.isfile(os.path.join(ruta, f))]
            m+=str(nou)+" "+e.split("/")[len(e.split("/"))-2]+"-"+e.split("/")[len(e.split("/"))-1]+"   ["+str(len(archivos))+"]"+"\n"
            nou+=1
        rp=m
    elif p.split("->:")[1].replace("\n","")[1]=="c":
        try:
            pi = tlo["alms"][int(p.split("->:")[1].replace("\n","").split("-")[1])]
            pf = i+"/ktm/"+pi.split("/")[len(pi.split("/"))-1]
            shutil.copytree(pi, pf)
            rp="CATALOGO EMBIADO"
        except FileExistsError:
            rp="ESTAMAL EL COMANDO ("+p.split("->:")[1].replace("\n","")+")"
    with open(i+"/ktm/ktm.txt", "w",encoding='utf-8') as file:
        mm=pdk.replace("...",rp)
        file.write(mm)
def chat(p,i): #chateo con ratas
    rp="..."
    if p.split("->:")[1].replace("\n","")=="%":rp="¡HOLA?"
    with open(i+"/ktm/ktm.txt", "w",encoding='utf-8') as file:
        mm=pdk.replace("...",rp)
        file.write(mm)
def mnal():    #manejo de almasenes
    x=0;global tlo
    while x<len(tlo["rg"]["reuv"]):
        print(x,tlo["rg"]["reuv"][x])
        x+=1
    print("\t|modificar ruta [#]\n\t|agregar ruta[//]")
    e=input("Elige >: ")
    if e.count("/")>0:
        ap=True;cp=""
        for i in tlo["rg"]["reuv"]:
            if e==i.split(":")[0]:ap=False;cp=i;break
        if ap:tlo["rg"]["reuv"].append(e+":")
        else:print("la ruta existe",i)
    else:
        print("ruta a modificar =>",tlo["rg"]["reuv"][int(e)])
        nw=input("reformar marcas de formato (x,y,z):> ")
        tlo["rg"]["reuv"][int(e)]=tlo["rg"]["reuv"][int(e)].split(":")[0]+":"+nw
        print("ruta modificada =>",tlo["rg"]["reuv"][int(e)])
def peti(el):  #petisiones
    p={}
    with open(tlo["rut"][el]+"/rbn.json", "r",encoding='utf-8') as file:
        p=json.load(file)
    print("Petisiones del contrato: ",p["pt"])
    com=input("ingresar [i], eliminar[e] >: ")
    lss=[
        ":reuv",
        ":enls:",
        ":tnd0",
        ":tnd1",
        ":tnd2",
        ":tnd3",
        ":tnd4",
        ":tnd5",
        ":tnd6",
        ":tnd7",
        ":tnd8",
        ":tnd9"
        ]
    lssp={
        ":reuv":"[0]- petision de reuvicasion de archibos",
        ":enls":"[1]- petision de enlazar archibos",
        ":tnd0":"[2]- petision de comando #0",
        ":tnd1":"[3]- petision de comando #1",
        ":tnd2":"[4]- petision de comando #2",
        ":tnd3":"[5]- petision de comando #3",
        ":tnd4":"[6]- petision de comando #4",
        ":tnd5":"[7]- petision de comando #5",
        ":tnd6":"[8]- petision de comando #6",
        ":tnd7":"[9]- petision de comando #7",
        ":tnd8":"[10]- petision de comando #8",
        ":tnd9":"[11]- petision de comando #9"
        }
    if com=="i":
        print("Ingresar petision:")
        if len(p["pt"])>0:
            for i in p["pt"]:
                for e in lssp:
                    if i.count(e)==0:print(lssp[e])
        else:
            for e in lssp:
                print(lssp[e])
    elif com=="e":
        print("Eliminar petision:")
        for i in p["pt"]:
            for e in lssp:
                if i.count(e)>0 and i.split(":")[0]==tlo["nm"]:print(lssp[e])
    e=int(input("Numero de petision >: "))
    if com=="i":
        col=""
        if lss[e].count(":")==2:
            x=0
            while x<len(tlo["rg"]["enls"]):
                print("archibo compartible","["+str(x)+"]",tlo["rg"]["enls"][x])
                x+=1
            col=input("Ponga los numeros que quiere ej[0,2,4,5] >: ")
            col=col.replace("[","").replace("[","")
        p["pt"].append(tlo["nm"]+lss[e]+col)
        with open(tlo["rut"][el]+"/rbn.json", "w",encoding='utf-8') as file:
            json.dump(p, file, indent=4, ensure_ascii=False)
def enls(o):   #ejecuta la funsion de enlasar de archibos
    with open(o+"/rbn.json", "r",encoding='utf-8') as file:
        p=json.load(file)
    for i in p["pt"]:
        if i.count(":enls:")>0:
            l=os.listdir(o)
            for g in i.split(":")[2].split(","):
                est=""
                for e in l:
                    if e==tlo["rg"]["enls"][int(g)].split("/")[len(tlo["rg"]["enls"][int(g)].split("/"))-1]:est=e;break
                if est!="":
                    orn="";cst=""
                    if os.path.exists(tlo["rg"]["enls"][int(g)]):orn=datetime.fromtimestamp(os.path.getmtime(tlo["rg"]["enls"][int(g)]))
                    if os.path.exists(o+"/"+e)                  :cst=datetime.fromtimestamp(os.path.getmtime(o+"/"+e))
                    print(g,"-T::",e,"-",orn," >< ", cst)
                    if  orn!="" and cst!="" and orn>cst:
                        print("ORIGINAl")
                        shutil.copy(tlo["rg"]["enls"][int(g)], o+"/"+tlo["rg"]["enls"][int(g)].split("/")[len(tlo["rg"]["enls"][int(g)].split("/"))-1])
                    elif orn!="" and cst!="" and orn<cst:
                        print("SATELITE")
                        shutil.copy(o+"/"+tlo["rg"]["enls"][int(g)].split("/")[len(tlo["rg"]["enls"][int(g)].split("/"))-1], tlo["rg"]["enls"][int(g)])
                else:
                    shutil.copy(tlo["rg"]["enls"][int(g)], o+"/"+tlo["rg"]["enls"][int(g)].split("/")[len(tlo["rg"]["enls"][int(g)].split("/"))-1])
def reuv(o):   #ejecuta la funsion de reuvicasion de archibos
    l=os.listdir(o)
    print(l)
    for i in l:
        for e in tlo["rg"]["reuv"]:
            for a in e.split(":")[1].split(","):
                if i.count("."+a)>0:
                    print("!!--:",e.split(":")[0]+"/"+i)
                    print("!!--:",o+"/"+i)
                    shutil.move(o+"/"+i,e.split(":")[0]+"/"+i)
                    print("-Archibo ",i," reuvicado")
def rata():    #busca y ejecuta los contratos
    for i in tlo["rut"]:
        if os.path.exists(i):
            try:
                os.mkdir(i+"/ktm")
                print("Directorio creado exitosamente")
            except FileExistsError:
                    print("El directorio ya existe")
            if not os.path.exists(i+"/ktm/ktm.txt"):
                with open(i+"/ktm/ktm.txt", "w",encoding='utf-8') as file:
                    file.write(pdk)
            if not os.path.exists(i+"/ktm/ik-rbn.html"):
                with open("ik-rbn.html", "r",encoding='utf-8') as file:
                    ik=file.read()
                with open(i+"/ktm/ik-rbn.html", "w",encoding='utf-8') as file:
                    file.write(ik)
            if not os.path.exists(i+"/rbn.json"):
                with open(i+"/rbn.json", "w",encoding='utf-8') as file:
                    mm="""{
                        "ps":["""+'"'+tlo["nm"]+'"'+"""],
                        "pt":[]
                    }"""
                    file.write(mm)
            with open(i+"/rbn.json", "r",encoding='utf-8') as file:
                p=json.load(file)
            for e in p["pt"]:
                if e.split(":")[0]==tlo["nm"]:
                    for a in tlo["rg"]:
                        if a==e.split(":")[1]:
                            if a=="reuv":reuv(i)
                            if a=="enls":enls(i)
            with open(i+"/ktm/ktm.txt", "r",encoding='utf-8') as file:
                p=file.read()
            if len(p.split("->:")[1].replace("\n",""))>0:
                print("!!--COMANT:",p.split("->:")[1].replace("\n",""),len(p.split("->:")[1].replace("\n","")))
                if   p.split("->:")[1].replace("\n","")=="":pass
                elif p.split("->:")[1].replace("\n","")[0]=="%":chat(p,i)
                elif p.split("->:")[1].replace("\n","")[0]=="$":cmal(p,i)
                else:
                    with open(i+"/ktm/ktm.txt", "w",encoding='utf-8') as file:
                        file.write(pdk)
def newt():  #nueba direccion
    com=input("Cual es la nueba ruta >: ")
    global tlo
    if com.count(".")==0:
        ap=True
        if len(tlo["rut"])>0:
            for i in tlo["rut"]:
                if com==i:ap=False
        if ap:tlo["rut"].append(com)
        with open(com+"/rbn.json", "w",encoding='utf-8') as file:
            mm="""{
                "ps":["""+'"'+tlo["nm"]+'"'+"""],
                "pt":[]
            }"""
            file.write(mm)
        print(tlo)
    else:
        ap=True
        if len(tlo["rg"]["enls"])>0:
            for i in tlo["rg"]["enls"]:
                if com==i:ap=False
        if ap:tlo["rg"]["enls"].append(com)
def vict():  #visualizar contratos
    x=0
    while x < len(tlo["rut"]):
        print(str(x)+"- ",tlo["rut"][x])
        x+=1
    return ""
p="u";rt="0";rc="0";itf={}
if  os.path.exists("ctt"):
    ctt=os.listdir("ctt")
else:
    os.mkdir("ctt")
if  os.path.exists("tlo.json"):
    with open("tlo.json", "r",encoding='utf-8') as file:
        tlo=json.load(file)
    print(tlo)
else:
    with open("tlo.json", "w",encoding='utf-8') as file:
        tlo={
            "nm":"Rata Azul del Nore",
            "rut":[],
            "rg":{
                "reuv": [],
                "enls": []
                },
            "tnd-l":[],
            "tnd-k":{
                "%":[],
                "#":[],
                "$":[]
                },
            "tnd0":{
                "id":""
                },
            "alms":[]
        }
        json.dump(tlo, file, indent=4, ensure_ascii=False)

def intf():
    global itf
    itf={
        "u":"""
    {}
    [x]RBN-USMEADOR
    +--------revisor: """+rt+"""
    +--------servidor: """+rc+"""
    |[.!k!c]
    +--------
    |usmear     [u/0]
    |servir     [s]
    |
    """,
        "k":"""
    [x]RBN-CONTRATOS
    +--------
    |[u!.!c]
    +--------
    |{...}
    |petisiones [p]
    |ruta nueva [r]
    |almacenes  [w]
    """,
        "c":"""
    {}
    [x]RBN-CHAT
    +--------
    |[u!k!.]
    +--------
    |{...}
    |[m]:memsajear
    |[e]:editar
    |
    {}
    """
    }
intf();rp="u";com=""
while com!="x":
    print("\n#=======================================================================#\n")
    if p=="k":
        vict()
    print(itf[p])
    print("#================")
    com=input("->: ")
    if   com=="u":p="u"
    elif com=="k":p="k"
    elif com=="c":p="c"
    if p=="u":
        if   com=="u":rt="1"
        elif com=="0":rt="0"
        elif com=="s":
            rc="1"
            puerto = 8000
            ip_local = obtener_ip_local()
            servidor = HTTPServer(("0.0.0.0", puerto), MiHandler)
            print(f"Servidor corriendo. Accede desde otro dispositivo con: http://{ip_local}:{puerto}")
            servidor.serve_forever()
    elif p=="k":
        if   com=="r":newt()
        elif com=="p":
            e=int(input("Cual numero de contrato eliges >: "))
            peti(e)
        elif com=="w":
            mnal()
    elif p=="c":
        pass
    if rt=="1":rata()
    intf()
    with open("tlo.json", "w",encoding='utf-8') as file:
        json.dump(tlo, file, indent=4, ensure_ascii=False)
