"""Draw the film's gold rosette without the answer for the inline player."""
import cv2
from film import base, draw, finalturn

t = 17.54
poster = draw(0, finalturn(t), 943, 448, 1, False, t)
path = base.parent / 'docs' / 'poster.jpg'
if not cv2.imwrite(str(path), poster[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94]):
    raise OSError(path)
