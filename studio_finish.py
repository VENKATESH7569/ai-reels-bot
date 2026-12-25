"""Studio finishing pass for animated portrait footage, before captions."""
import math
import skia as sk


def finish(image, seconds, total):
    """Keep the stage intact and time the gold progress rule across cuts."""
    width, height = image.width(), image.height()
    surface = sk.Surface(width, height)
    canvas = surface.getCanvas()
    canvas.drawImage(image, 0, 0)
    canvas.scale(width / 720, height / 1280)
    ink = sk.Paint(AntiAlias=True)
    ink.setShader(sk.GradientShader.MakeLinear(
        [(0, 856), (0, 1280)], [0x00061020, 0xAC061020]
    ))
    canvas.drawRect(sk.Rect.MakeXYWH(0, 856, 720, 424), ink)
    gold = sk.Paint(AntiAlias=True)
    for j in range(28):
        speed = 11 + (17 * j) % 39
        x = (113 * j + 16 * math.sin(seconds + j) + seconds * 5) % 720
        y = (197 * j - seconds * speed) % 860
        if 120 < x < 600 and y > 190:
            continue
        alpha = int((82 + 42 * math.sin(2 * seconds + j)) * min(1, y / 55, (860 - y) / 55))
        gold.setARGB(alpha, 255, 214, 139)
        canvas.drawCircle(x, y, 1 + j % 3 * .55, gold)
    if total > 0:
        edge = 120 + 480 * max(0, min(1, seconds / total))
        gold.setStrokeWidth(2)
        gold.setARGB(65, 255, 247, 229)
        canvas.drawLine(120, 1148, 600, 1148, gold)
        gold.setARGB(224, 255, 210, 121)
        canvas.drawLine(120, 1148, edge, 1148, gold)
        canvas.drawCircle(edge, 1148, 3, gold)
    return surface.makeImageSnapshot()
