"""Draw atelier/Pixel.ttf, the pixel font of Conky Atelier. The letters are drawn here, on a grid of 5 × 7 squares.

Usage: python3 tools/pixel_font.py [file]"""
import struct
import sys
from pathlib import Path

FAMILY = "Atelier Pixel"
SQUARE = 100  # font units, for an em of ten squares
# One number for each row, from the top. The rows after the seventh go under the line.
LETTERS = {
    "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E", "D": "1E11111111111E", "E": "1F10101E10101F",
    "F": "1F10101E101010", "G": "0E11101711110F", "H": "1111111F111111", "I": "0E04040404040E", "J": "0702020202120C",
    "K": "11121418141211", "L": "1010101010101F", "M": "111B1515111111", "N": "11111915131111", "O": "0E11111111110E",
    "P": "1E11111E101010", "Q": "0E11111115120D", "R": "1E11111E141211", "S": "0F10100E01011E", "T": "1F040404040404",
    "U": "1111111111110E", "V": "11111111110A04", "W": "111111151515" "0A", "X": "11110A040A1111", "Y": "11110A04040404",
    "Z": "1F01020408101F",
    "a": "00000E010F110F", "b": "10101E1111111E", "c": "00000E1110110E", "d": "01010F1111110F", "e": "00000E111F100E",
    "f": "06081C08080808", "g": "00000F1111110F010E", "h": "10101E11111111", "i": "04000404040404", "j": "0200020202020212" "0C",
    "k": "10101214181412", "l": "0808080808080C", "m": "00001A15151515", "n": "00001E11111111", "o": "00000E1111110E",
    "p": "00001E1111111E1010", "q": "00000F1111110F0101", "r": "00001618101010", "s": "00000F100E011E", "t": "08081C08080806",
    "u": "0000111111130D", "v": "00001111110A04", "w": "0000111115150A", "x": "0000110A040A11", "y": "00001111111" "10F010E",
    "z": "00001F0204081F",
    "0": "0E11131519110E", "1": "040C040404040E", "2": "0E11010608101F", "3": "1F02040201110E", "4": "02060A121F0202",
    "5": "1F101E0101110E", "6": "0608101E11110E", "7": "1F010204080808", "8": "0E11110E11110E", "9": "0E11110F01020C",
    "!": "04040404040004", '"': "0A0A0000000000", "#": "0A0A1F0A1F0A0A", "$": "040F140E051E04", "%": "18190204081303",
    "&": "0C12140815120D", "'": "04040000000000", "(": "02040808080402", ")": "08040202020408", "*": "00150E1F0E1500",
    "+": "0004041F040400", ",": "00000000000404" "08", "-": "0000001F000000", ".": "00000000000004", "/": "01010204081010",
    ":": "00000400000400", ";": "00000400000404" "08", "<": "02040810080402", "=": "00001F001F0000", ">": "08040201020408",
    "?": "0E110102040004", "@": "0E11171517100E", "[": "0E08080808080E", "\\": "10100804020101", "]": "0E02020202020E",
    "^": "040A1100000000", "_": "0000000000001F", "`": "08040000000000", "{": "02040408040402", "|": "04040404040404",
    "}": "08040402040408", "~": "00000815020000",
    "°": "0E0A0E00000000", "·": "00000004000000", "•": "00000E0E0E0000", "—": "0000001F000000", "–": "0000000E000000",
    "’": "04040800000000", "“": "0A0A0000000000", "”": "0A0A0000000000", "«": "000009121209" "00", "»": "0000120909" "1200",
    "×": "0000110A040A11", "€": "0708" "1C081C0807", "…": "00000000000015",
    "↓": "0404040415" "0E04", "↑": "040E1504040404", "→": "0004021F020400", "←": "0004081F080400",
    "♥": "000A1F1F0E0400", "★": "04040E1F0E0A11", "▶": "10181C1E1C1810", "■": "001F1F1F1F1F00",
    "œ": "00000A15171" "40B", "Œ": "0F14141714140F", "æ": "00001A05" "0F140B", "ß": "0C12121C12111" "6",
}
MARKS = {"̀": "0804", "́": "0204", "̂": "040A", "̈": "0A00", "̃": "0D16"}
MARKED = {"̀": "AEUaeu", "́": "AEIOUaeiou", "̂": "AEIOUaeiou", "̈": "AEIOUaeiouy", "̃": "ANOano"}


def grid(text):
    return [int(text[i:i + 2], 16) for i in range(0, len(text), 2)]


def shapes():
    """Rows of each character. The first row is two squares above a capital letter."""
    from unicodedata import normalize

    found = {" ": [0]}
    for letter, rows in LETTERS.items():
        found[letter] = [0, 0, *grid(rows)]
    for mark, letters in MARKED.items():
        for letter in letters:
            rows = list(found[letter])
            top = 0 if letter.isupper() else 2
            rows[top:top + 2] = grid(MARKS[mark])
            found[normalize("NFC", letter + mark)] = rows
    for letter, base in (("ç", "c"), ("Ç", "C")):
        found[letter] = [*found[base], 0x04, 0x0C]
    return found


def outline(rows):
    """Contours of the filled squares, and the width taken by the character."""
    used = 0
    for row in rows:
        used |= row
    if not used:
        return [], 4
    left, right = 5 - used.bit_length(), next(i for i in range(5) if used >> i & 1)
    cells = {(x - left, 8 - y) for y, row in enumerate(rows) for x in range(5) if row >> (4 - x) & 1}
    edges = {}
    for x, y in cells:
        around = (((x - 1, y), (x, y), (x, y + 1)), ((x, y + 1), (x, y + 1), (x + 1, y + 1)),
                  ((x + 1, y), (x + 1, y + 1), (x + 1, y)), ((x, y - 1), (x + 1, y), (x, y)))
        for near, start, end in around:
            if near not in cells:
                edges.setdefault(start, []).append(end)
    contours = []
    while edges:
        first = at = min(edges)
        path = []
        while at in edges:
            ends = edges[at]
            end = ends.pop()
            if not ends:
                del edges[at]
            path.append(at)
            at = end
            if at == first:
                break
        turns = [p for i, p in enumerate(path)
                 if not (path[i - 1][0] == p[0] == path[(i + 1) % len(path)][0]
                         or path[i - 1][1] == p[1] == path[(i + 1) % len(path)][1])]
        contours.append([(x * SQUARE, y * SQUARE) for x, y in turns])
    return contours, 6 - left - right


def glyph(contours):
    if not contours:
        return b""
    points = [p for contour in contours for p in contour]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    data = struct.pack(">hhhhh", len(contours), min(xs), min(ys), max(xs), max(ys))
    last = -1
    for contour in contours:
        last += len(contour)
        data += struct.pack(">H", last)
    data += struct.pack(">H", 0) + b"\1" * len(points)
    for values in (xs, ys):
        before = 0
        for value in values:
            data += struct.pack(">h", value - before)
            before = value
    return data + b"\0" * (-len(data) % 4)


def names():
    texts = {0: "Drawn for Conky Atelier. You may use, modify and share it freely.", 1: FAMILY, 2: "Regular", 3: FAMILY,
             4: FAMILY, 5: "Version 1.0", 6: FAMILY.replace(" ", "")}
    records, data = b"", b""
    for key, text in texts.items():
        raw = text.encode("utf-16-be")
        records += struct.pack(">HHHHHH", 3, 1, 0x409, key, len(raw), len(data))
        data += raw
    return struct.pack(">HHH", 0, len(texts), 6 + len(records)) + records + data


def table(codes):
    """Characters to glyphs. One segment for each character is enough for a small font."""
    ends = [*codes, 0xFFFF]
    count = len(ends)
    power = 1
    while power * 2 <= count:
        power *= 2
    deltas = [(i + 1 - code) % 65536 for i, code in enumerate(codes)] + [1]
    body = struct.pack(">HHHH", count * 2, power * 2, power.bit_length() - 1, (count - power) * 2)
    body += struct.pack(f">{count}H", *ends) + b"\0\0" + struct.pack(f">{count}H", *ends)
    body += struct.pack(f">{count}H", *deltas) + b"\0\0" * count
    return struct.pack(">HHHHI", 0, 1, 3, 1, 12) + struct.pack(">HHH", 4, len(body) + 6, 0) + body


def checksum(data):
    data += b"\0" * (-len(data) % 4)
    return sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xFFFFFFFF


def font():
    letters = dict(sorted(shapes().items()))
    drawn = [outline([0, 0, 0x1F, *[0x11] * 5, 0x1F]), *map(outline, letters.values())]
    glyphs, metrics, places, count = b"", b"", [0], len(drawn)
    for contours, width in drawn:
        data = glyph(contours)
        glyphs += data
        places.append(len(glyphs))
        metrics += struct.pack(">Hh", width * SQUARE, 0)
    widest = max(width for _, width in drawn) * SQUARE
    points = max(sum(map(len, contours)) for contours, _ in drawn)
    parts = max(len(contours) for contours, _ in drawn)
    codes = list(map(ord, letters))
    tables = {
        b"OS/2": struct.pack(">HhHHH10h", 4, 6 * SQUARE, 400, 5, 0, 500, 500, 0, 0, 500, 500, 0, 500, 50, 300)
        + struct.pack(">h", 0) + bytes(10) + struct.pack(">4I", 1, 0, 0, 0) + b"ATLR"
        + struct.pack(">HHH", 0x40, min(codes), max(codes)) + struct.pack(">hhhHH", 900, -200, 0, 900, 200)
        + struct.pack(">II", 1, 0) + struct.pack(">hhHHH", 500, 700, 0, 32, 1),
        b"cmap": table(codes),
        b"glyf": glyphs,
        b"head": struct.pack(">IIIIHHQQhhhhHHhhh", 0x10000, 0x10000, 0, 0x5F0F3CF5, 3, 1000, 0, 0, 0, -200, 500, 900, 0, 8, 2, 1, 0),
        b"hhea": struct.pack(">IhhhHhhhhhhhhhhhH", 0x10000, 900, -200, 0, widest, 0, 0, 500, 1, 0, 0, 0, 0, 0, 0, 0, count),
        b"hmtx": metrics,
        b"loca": struct.pack(f">{count + 1}I", *places),
        b"maxp": struct.pack(">IHHHHHHHHHHHHHH", 0x10000, count, points, parts, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0),
        b"name": names(),
        b"post": struct.pack(">IIhhIIIII", 0x30000, 0, -100, SQUARE, 0, 0, 0, 0, 0),
    }
    power = 1
    while power * 2 <= len(tables):
        power *= 2
    head = struct.pack(">IHHHH", 0x10000, len(tables), power * 16, power.bit_length() - 1, (len(tables) - power) * 16)
    at, body, places = len(head) + 16 * len(tables), b"", {}
    for tag, data in tables.items():
        places[tag] = at + len(body)
        head += struct.pack(">4sIII", tag, checksum(data), places[tag], len(data))
        body += data + b"\0" * (-len(data) % 4)
    raw = bytearray(head + body)
    struct.pack_into(">I", raw, places[b"head"] + 8, (0xB1B0AFBA - checksum(bytes(raw))) & 0xFFFFFFFF)
    return bytes(raw)


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "atelier/Pixel.ttf"
    path.write_bytes(font())
