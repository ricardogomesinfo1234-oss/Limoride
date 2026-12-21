"""Lee naran pakote no versaun husi file APK (AndroidManifest.xml bináriu), la presiza biblioteka seluk."""
import struct
import zipfile

MANIFEST_MAKS = 2 * 1024 * 1024


class ApkSala(Exception):
    pass


def versaun_num(versaun):
    """'1.0.37' -> (1, 0, 37). Testu sala = ()."""
    try:
        return tuple(int(p) for p in str(versaun).strip().split('.'))
    except ValueError:
        return ()


def versaun_foun_liu(foun, tuan):
    a, b = versaun_num(foun), versaun_num(tuan)
    n = max(len(a), len(b))
    return bool(a and b) and a + (0,) * (n - len(a)) > b + (0,) * (n - len(b))


def _testu(dadus, inisiu):
    """Lista testu (string pool)."""
    _, _, _, total, _, flags, testu_inisiu = struct.unpack_from('<HHIIIII', dadus, inisiu)
    lista = []
    for i in range(total):
        p = inisiu + testu_inisiu + struct.unpack_from('<I', dadus, inisiu + 28 + i * 4)[0]
        if flags & 0x100:                       # UTF-8: naruk (karakter), naruk (byte)
            p += 2 if dadus[p] & 0x80 else 1
            n = dadus[p]
            p += 1
            if n & 0x80:
                n = ((n & 0x7F) << 8) | dadus[p]
                p += 1
            lista.append(dadus[p:p + n].decode('utf-8', 'replace'))
        else:                                   # UTF-16
            n = struct.unpack_from('<H', dadus, p)[0]
            lista.append(dadus[p + 2:p + 2 + n * 2].decode('utf-16-le', 'replace'))
    return lista


def lee_apk(arkivu):
    """Return (pakote, versaun), ex. ('tl.limoride.limoride_driver', '1.0.31'). La'ós APK = ApkSala."""
    try:
        arkivu.seek(0)
        with zipfile.ZipFile(arkivu) as z:
            if z.getinfo('AndroidManifest.xml').file_size > MANIFEST_MAKS:
                raise ApkSala
            dadus = z.read('AndroidManifest.xml')
        testu = _testu(dadus, 8)
        p = 8 + struct.unpack_from('<I', dadus, 12)[0]
        while p < len(dadus):
            tipu, _, tamanu = struct.unpack_from('<HHI', dadus, p)
            if tipu == 0x0102:                  # elementu dahuluk = <manifest>
                inisiu, _, total = struct.unpack_from('<HHH', dadus, p + 24)
                atributu = {}
                for i in range(total):
                    _, naran, _, _, _, tipu_valor, valor = struct.unpack_from(
                        '<IIIHBBI', dadus, p + 16 + inisiu + i * 20)
                    if tipu_valor == 3:
                        atributu[testu[naran]] = testu[valor]
                return atributu['package'], atributu['versionName']
            if tamanu < 8:
                break
            p += tamanu
    except (zipfile.BadZipFile, KeyError, IndexError, struct.error, OSError, RuntimeError, NotImplementedError):
        pass
    finally:
        arkivu.seek(0)
    raise ApkSala
