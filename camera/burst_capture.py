"""Rafaga: foto tras foto en las dos camaras, a resolucion completa.

El modo normal de captura (``StereoCamera.capture_stereo_pair``) lanza un
``libcamera-jpeg`` nuevo por cada foto. Ese arranque, mas el ``-t 2000`` que
espera a que el AE se asiente, es lo que cuesta: el sensor no es el cuello de
botella. Para una tanda de decenas de pares hay que mantener **un proceso
vivo por camara** durante toda la rafaga.

**rpicam-still no sirve para esto, y lo dice la documentacion.** La pagina
oficial de Raspberry Pi (Camera software, seccion de rpicam-apps) afirma que
rpicam-still no soporta captura en rafaga, y propone en su lugar
``rpicam-vid --codec mjpeg --segment 1``, que escribe **un JPEG por
fotograma**. Eso es lo que hace este modulo.

**Y no, no baja la resolucion.** La duda razonable es que "modo video" en el
IMX477 suele significar un modo del sensor binado o recortado. Por eso aqui
se fuerza ``--mode 4056:3040:12:P``, y la documentacion dice que ``--mode``
aplica a "stored videos and stills": el sensor se lee entero igual que en una
foto. Lo que si cambia es el codificador, que pasa a ser el de MJPEG, por eso
se pide ``--quality 95`` y no el **50 que trae por defecto**, que si seria una
perdida de calidad real y silenciosa.

Sincronizacion
--------------

Dos procesos independientes no disparan a la vez. rpicam-vid trae
``--sync server`` y ``--sync client`` para eso: un proceso manda mensajes de
tiempo y el otro alarga o acorta la duracion de sus fotogramas hasta
alcanzarlo. Con camaras **del mismo modelo en la misma Raspberry**, que es
justo este caso, la documentacion da un acuerdo de "several tens of
microseconds" en el inicio de fotograma. Tres consecuencias practicas:

* **El cliente arranca primero.** Lo dice la documentacion y ademas el
  cliente espera sin hacer nada hasta ver un servidor.
* **Hay carrera de entrada.** El servidor corre un numero fijo de fotogramas
  antes del punto de sincronismo, 100 por defecto, y ese numero vive en el
  fichero de tuning, no en un flag. A resolucion completa son varios
  segundos tirados. Por eso se piden ``RODAJE + n_pares`` fotogramas y se
  emparejan **los ultimos**, que es correcto tanto si los de rodaje se
  escriben a disco como si no.
* **El 3A no se sincroniza.** La documentacion es explicita: con dos
  procesos no hay forma de sincronizar exposicion y balance de blancos, y
  recomienda pasarlos a manual. Para un par estereo eso no es un detalle de
  gusto: si una camara decide exponer distinto que la otra a mitad de la
  tanda, el par deja de ser comparable. ``AjustesRafaga`` deja fijar
  obturador, ganancia y ganancias de blanco, y **avisa si se deja en auto**.

Lo que este modulo NO puede prometer
------------------------------------

La velocidad real. El IMX477 a 4056x3040 tiene un techo de fotogramas que
depende del modo y de la carga, y ni la documentacion ni este codigo la
miden. Por eso ``resultado()`` devuelve el ritmo **medido** de la tanda que
se acaba de correr, y ``tools/probar_rafaga.py`` existe para contestar esa
pregunta con numeros en la Pi en vez de con una estimacion aqui.

Nada de este modulo importa PyQt ni abre una camara al importarse, asi que
el emparejado y la construccion de comandos se pueden ejercitar en Windows.
"""
from __future__ import annotations

import logging
import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

#: Fotogramas que el servidor corre antes del punto de sincronismo. La
#: documentacion dice 100 por defecto y que el valor vive en el fichero de
#: tuning, asi que esto es una suposicion informada y no una certeza: por eso
#: el emparejado toma los ultimos n_pares en vez de descartar exactamente
#: este numero.
RODAJE_SYNC = 100

#: Nombre de los ficheros que escribe cada proceso dentro de la carpeta de
#: trabajo. El %05d lo rellena rpicam-vid con el contador de --segment.
PATRON_CRUDO = "cam{cam}_%05d.jpg"
_RE_CRUDO = re.compile(r"^cam(\d)_(\d+)\.jpg$")


@dataclass
class AjustesRafaga:
    """Lo que decide el operador antes de disparar."""

    n_pares: int = 30
    fps: float = 5.0
    calidad: int = 95             # MJPEG, 1 a 100. El defecto de rpicam es 50
    sincronizar: bool = True

    # 3A en manual. Cero significa dejarlo en automatico, que es comodo para
    # una prueba y malo para una medida: ver el aviso de validar().
    shutter_us: int = 0
    ganancia: float = 0.0
    awb_rojo: float = 0.0
    awb_azul: float = 0.0

    @property
    def rodaje_segundos(self) -> float:
        """Lo que se espera antes del primer par guardado, por el sincronismo.

        Son RODAJE_SYNC fotogramas al ritmo pedido, asi que **baja el ritmo
        y sube la espera**: a 2 fps son 50 segundos de nada antes de empezar.
        Es la pega de --sync y hay que verla antes de pulsar, no despues.
        """
        if not self.sincronizar or self.fps <= 0:
            return 0.0
        return RODAJE_SYNC / self.fps

    def avisos(self) -> List[str]:
        """Lo que hay que decirle al operador antes de disparar, si algo."""
        fuera = []
        if self.rodaje_segundos > 20.0:
            fuera.append(
                f"el sincronismo va a esperar {self.rodaje_segundos:.0f} s "
                f"antes del primer par ({RODAJE_SYNC} fotogramas a "
                f"{self.fps:g} fps): sube el ritmo o quita --sync")
        if self.shutter_us <= 0 or self.ganancia <= 0:
            fuera.append(
                "exposicion en automatico: las dos camaras la ajustan por "
                "su cuenta y pueden separarse a mitad de la tanda")
        if self.awb_rojo <= 0 or self.awb_azul <= 0:
            fuera.append(
                "balance de blancos en automatico: mismo problema que la "
                "exposicion")
        if self.calidad < 90:
            fuera.append(
                f"calidad JPEG {self.calidad}: por debajo de 90 el "
                "codificador MJPEG se come detalle del hilo")
        return fuera


@dataclass
class ResultadoRafaga:
    """Lo que de verdad paso, que es lo unico que contesta 'cuan rapido'."""

    pares: List[Path] = field(default_factory=list)
    segundos: float = 0.0
    crudos_por_camara: Dict[int, int] = field(default_factory=dict)
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.error is None and bool(self.pares)

    @property
    def fps_medido(self) -> float:
        return len(self.pares) / self.segundos if self.segundos > 0 else 0.0

    def resumen(self) -> str:
        if self.error:
            return f"rafaga fallida: {self.error}"
        return (f"{len(self.pares)} pares en {self.segundos:.1f} s "
                f"({self.fps_medido:.2f} pares/s, "
                f"{1000.0 / self.fps_medido:.0f} ms entre pares)"
                if self.fps_medido > 0 else "rafaga vacia")


def construir_cmd(camera_settings, camera_id: int, salida: str,
                  n_fotogramas: int, aj: AjustesRafaga,
                  sync: Optional[str] = None) -> List[str]:
    """El comando de una camara, como lista de argumentos.

    Funcion pura a proposito: se puede comprobar en una maquina sin camara,
    que es donde se escribe este codigo.
    """
    ancho, alto = camera_settings.capture_resolution
    maxw, maxh = camera_settings.max_resolution
    cmd = [
        "rpicam-vid", "-n",
        "--camera", str(camera_id),
        # Mismo --mode que la captura de una sola foto: lectura de sensor
        # completo, sin recorte ni binning.
        "--mode", f"{maxw}:{maxh}:{camera_settings.sensor_mode_bits}:P",
        "--width", str(ancho), "--height", str(alto),
        "--codec", "mjpeg",
        # Un fichero por fotograma. Es la receta que da la documentacion
        # oficial cuando se le pregunta por rafaga.
        "--segment", "1",
        "--quality", str(aj.calidad),
        # Cada JPEG al disco en cuanto se termina de escribir, para que una
        # tanda interrumpida deje ficheros completos y no medio escritos.
        "--flush",
        "--framerate", f"{aj.fps:g}",
        # --frames manda sobre el timeout, asi que no hace falta -t.
        "--frames", str(n_fotogramas),
        "-o", salida,
    ]
    if aj.shutter_us > 0:
        cmd += ["--shutter", str(aj.shutter_us)]
    if aj.ganancia > 0:
        cmd += ["--gain", f"{aj.ganancia:g}"]
    if aj.awb_rojo > 0 and aj.awb_azul > 0:
        cmd += ["--awbgains", f"{aj.awb_rojo:g},{aj.awb_azul:g}"]
    if sync:
        cmd += ["--sync", sync]
    return cmd


def listar_crudos(carpeta: Path) -> Dict[int, List[Path]]:
    """Los JPEG que dejo cada camara, ordenados por su contador."""
    por_camara: Dict[int, List[Tuple[int, Path]]] = {}
    for f in carpeta.iterdir():
        m = _RE_CRUDO.match(f.name)
        if m:
            por_camara.setdefault(int(m.group(1)), []).append(
                (int(m.group(2)), f))
    return {cam: [p for _, p in sorted(v)] for cam, v in por_camara.items()}


def emparejar(carpeta: Path, destino: Path, marca: str, n_pares: int,
              cam_izq: int = 0, cam_der: int = 1,
              borrar_crudos: bool = True) -> Tuple[List[Path], Dict[int, int]]:
    """Convertir los crudos en carpetas de par, como las de siempre.

    Se toman **los ultimos** ``n_pares`` de cada camara, no los primeros.
    Asi la carrera de entrada del sincronismo se descarta sola, se escriba o
    no a disco, que es lo que no se sabe de antemano.

    La distribucion de salida es una carpeta por par, con ``left.jpg`` y
    ``right.jpg`` dentro, que es exactamente lo que ya lee la pagina de
    Procesamiento. Una rafaga no necesita formato propio.
    """
    crudos = listar_crudos(carpeta)
    cuenta = {cam: len(v) for cam, v in crudos.items()}
    izq, der = crudos.get(cam_izq, []), crudos.get(cam_der, [])
    if not izq or not der:
        return [], cuenta

    n = min(len(izq), len(der), n_pares)
    izq, der = izq[-n:], der[-n:]

    destino.mkdir(parents=True, exist_ok=True)
    pares: List[Path] = []
    for i, (a, b) in enumerate(zip(izq, der), start=1):
        d = destino / f"stereo_{marca}_{i:04d}"
        d.mkdir(exist_ok=True)
        (shutil.move if borrar_crudos else shutil.copy2)(str(a), str(d / "left.jpg"))
        (shutil.move if borrar_crudos else shutil.copy2)(str(b), str(d / "right.jpg"))
        pares.append(d)

    if borrar_crudos:
        for sobra in list(carpeta.iterdir()):
            if _RE_CRUDO.match(sobra.name):
                sobra.unlink()
    return pares, cuenta


class RafagaEstereo:
    """Dispara la tanda. Es la unica parte que necesita la Raspberry."""

    def __init__(self, camera_config, cam_izq: int = 0, cam_der: int = 1,
                 destino: Path = Path("data/captures")):
        self.config = camera_config
        self.cam_izq, self.cam_der = cam_izq, cam_der
        self.destino = Path(destino)
        self._parar = threading.Event()
        self._procesos: List[subprocess.Popen] = []

    def parar(self) -> None:
        """Cortar la tanda. Los pares ya escritos se conservan."""
        self._parar.set()
        for p in self._procesos:
            if p.poll() is None:
                p.terminate()

    def correr(self, aj: AjustesRafaga, aviso=None) -> ResultadoRafaga:
        """Lanzar las dos camaras, esperar y emparejar.

        ``aviso`` es un callable que recibe una linea de texto cada vez que
        pasa algo. El operador tiene que ver que la tanda avanza, que es lo
        que pidio: no hay barra de progreso fiable porque rpicam-vid no
        informa de su contador, asi que se cuentan los ficheros en disco.
        """
        def di(linea: str) -> None:
            logger.info(linea)
            if aviso:
                aviso(linea)

        self._parar.clear()
        self._procesos = []
        marca = time.strftime("%Y%m%d_%H%M%S")
        trabajo = self.destino / f".rafaga_{marca}"
        trabajo.mkdir(parents=True, exist_ok=True)

        rodaje = RODAJE_SYNC if aj.sincronizar else 0
        n_fot = aj.n_pares + rodaje
        for linea in aj.avisos():
            di(f"aviso: {linea}")
        if aj.sincronizar:
            di(f"sincronismo activo: {rodaje} fotogramas de carrera de "
               f"entrada antes de los {aj.n_pares} que se guardan")

        izq_set = self.config.left_camera
        der_set = self.config.right_camera
        cmd_der = construir_cmd(
            der_set, self.cam_der,
            str(trabajo / PATRON_CRUDO.format(cam=self.cam_der)),
            n_fot, aj, "client" if aj.sincronizar else None)
        cmd_izq = construir_cmd(
            izq_set, self.cam_izq,
            str(trabajo / PATRON_CRUDO.format(cam=self.cam_izq)),
            n_fot, aj, "server" if aj.sincronizar else None)

        t0 = time.time()
        try:
            # El cliente primero: lo dice la documentacion, y ademas espera
            # sin consumir fotogramas hasta que ve al servidor.
            di(f"CAM{self.cam_der} (cliente) arrancando")
            self._procesos.append(subprocess.Popen(
                cmd_der, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE))
            time.sleep(0.4)
            di(f"CAM{self.cam_izq} (servidor) arrancando")
            self._procesos.append(subprocess.Popen(
                cmd_izq, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE))

            ultimo = -1
            while any(p.poll() is None for p in self._procesos):
                if self._parar.is_set():
                    di("parada pedida por el operador")
                    break
                hechos = min(
                    (len(v) for v in listar_crudos(trabajo).values()),
                    default=0)
                if hechos != ultimo:
                    ultimo = hechos
                    if hechos > rodaje:
                        di(f"par {hechos - rodaje} de {aj.n_pares}")
                    elif aj.sincronizar:
                        di(f"sincronizando, {hechos} de {rodaje}")
                time.sleep(0.25)

            for p in self._procesos:
                try:
                    p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill()
            segundos = time.time() - t0

            fallo = next((p for p in self._procesos if p.returncode not in (0, None)
                          and not self._parar.is_set()), None)
            if fallo is not None:
                err = (fallo.stderr.read().decode("utf-8", "replace")
                       if fallo.stderr else "")
                return ResultadoRafaga(
                    segundos=segundos,
                    error=f"rpicam-vid devolvio {fallo.returncode}: "
                          f"{err.strip()[:400]}")

            pares, cuenta = emparejar(trabajo, self.destino, marca,
                                      aj.n_pares, self.cam_izq, self.cam_der)
            if len(set(cuenta.values())) > 1:
                di(f"aviso: las camaras no escribieron lo mismo, {cuenta}. "
                   f"Se emparejaron los ultimos {len(pares)}")
            res = ResultadoRafaga(pares=pares, segundos=segundos,
                                  crudos_por_camara=cuenta)
            di(res.resumen())
            return res
        except FileNotFoundError:
            return ResultadoRafaga(
                segundos=time.time() - t0,
                error="no se encontro rpicam-vid: esto solo corre en la "
                      "Raspberry con rpicam-apps instalado")
        except Exception as exc:                      # noqa: BLE001
            logger.exception("rafaga fallida")
            return ResultadoRafaga(segundos=time.time() - t0, error=str(exc))
        finally:
            try:
                if trabajo.exists() and not any(trabajo.iterdir()):
                    trabajo.rmdir()
            except OSError:
                pass
