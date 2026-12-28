"""Atlas des vignettes d'arbres et des feuillages."""
import numpy as np, cv2, sys
O = sys.argv[1]; T = '/data/city/tree/'; C = 256; A = np.zeros((10 * C, 8 * C, 4), 'u1'); B = np.zeros((10 * C, 8 * C, 3), 'u1')
for i in range(80):
    q = np.fromfile(f'{T}{i}_c.raw', 'u1').reshape(C, C, 4)[::-1]; n = np.fromfile(f'{T}{i}_n.raw', 'u1').reshape(C, C, 4)[::-1]; sp, k = divmod(i, 16); el, az = divmod(k, 8); y, x = (sp * 2 + el) * C, az * C; q = q.copy(); l = q[..., :3] / 255.; q[..., :3] = np.clip(np.where(l <= .0031308, l * 12.92, 1.055 * np.maximum(l, 1e-9) ** (1 / 2.4) - .055) * 255 + .5, 0, 255); A[y:y + C, x:x + C] = q; B[y:y + C, x:x + C] = n[..., :3]
cv2.imwrite(f'{O}/treec.webp', A[..., [2, 1, 0, 3]], [cv2.IMWRITE_WEBP_QUALITY, 88]); cv2.imwrite(f'{O}/treen.webp', B[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 88])
L = np.full((512, 512 * 6, 4), 255, 'u1')
for i in range(5):
    q = cv2.imread(f'{T}leaf{i}.png', cv2.IMREAD_UNCHANGED); m = q[..., 3] > 100; c = q[..., :3].astype('f4'); c[~m] = 0; w = m.astype('f4')
    for s in (3, 9, 27, 81): b = cv2.GaussianBlur(c, (0, 0), s); k = cv2.GaussianBlur(w, (0, 0), s); f = b / np.maximum(k, 1e-4)[..., None]; h = (w < .5) & (k > 1e-3); c[h] = f[h]; w[h] = 1        # couleur prolongée sous la transparence
    L[:, i * 512:i * 512 + 512, :3] = np.clip(c, 0, 255); L[:, i * 512:i * 512 + 512, 3] = q[..., 3]
cv2.imwrite(f'{O}/leaf.webp', L, [cv2.IMWRITE_WEBP_QUALITY, 90])
