import io

import segno


def render_qr_png(data: str) -> bytes:
    buf = io.BytesIO()
    # segno writes PNG itself, so no Pillow is needed
    segno.make(data, error="m").save(buf, kind="png", scale=8, border=3)
    return buf.getvalue()
