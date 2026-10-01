from PIL import Image
import matplotlib.pyplot as plt

p1 = "figures/single_gap_250um_glass300um_feedback_pullin_repeat.png"
p2 = "figures/single_gap_1mm_glass2mm_feedback_pullin.png"

im1 = Image.open(p1).convert("RGB")
im2 = Image.open(p2).convert("RGB")
W = max(im1.width, im2.width)


def pad_to_width(im, width):
    if im.width == width:
        return im
    canvas = Image.new("RGB", (width, im.height), "white")
    x = (width - im.width) // 2
    canvas.paste(im, (x, 0))
    return canvas


im1 = pad_to_width(im1, W)
im2 = pad_to_width(im2, W)
gap = 40
combined = Image.new("RGB", (W, im1.height + gap + im2.height), "white")
combined.paste(im1, (0, 0))
combined.paste(im2, (0, im1.height + gap))

out = "figures/pullin_comparison_vertical.png"
combined.save(out, quality=95)

plt.figure(figsize=(10, 15))
plt.imshow(combined)
plt.axis("off")
plt.tight_layout()
plt.show()
