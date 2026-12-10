"""Void Punk — table de cartes pixel art haute densité.

Direction artistique : sprites pixel 14x16, cadres biseautés, rampes de
couleur par biome, dithering ordonné, HUD en plaques rivetées.
Fond de plateau : image fixe ou GIF animé (nécessite Pillow pour l'animation).

API publique conservée : Display(root, partie, on_jouer_carte, on_action,
on_nouvelle_partie, palette, police, taille_police), afficher_vue(),
masquer_vue(), rafraichir(), demander_ligne(), afficher_actions().
Ajouts : definir_fond(chemin), basculer_fond(), charger_fond().
"""

from __future__ import annotations

import os
import random
import tkinter as tk
from tkinter import filedialog

try:
    from PIL import Image, ImageDraw, ImageTk, ImageSequence

    _PIL = True
except ImportError:  # dégradé : fond fixe seulement
    _PIL = False


# --------------------------------------------------------------------------
# Utilitaires couleur
# --------------------------------------------------------------------------

def _hex(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def _parse(c: str):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def _mix(c1: str, c2: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    a, b = _parse(c1), _parse(c2)
    return _hex(tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3)))


def _eclair(c: str, t: float = 0.18) -> str:
    return _mix(c, "#ffffff", t)


def _assombri(c: str, t: float = 0.25) -> str:
    return _mix(c, "#000000", t)


# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------

PEAU = _hex((232, 194, 156))
PEAU_OMBRE = _hex((176, 132, 98))
BLANC = _hex((246, 244, 232))
INK = _hex((16, 12, 20))

PALETTES_DA = {
    "ville": {
        "label": "VILLE",
        "sol": ["#e2c47a", "#d0ad64", "#bb9550", "#a37c40"],
        "mur": ["#7d3a24", "#5a2818", "#371710"],
        "sd": "#4a2418", "sm": "#8a4a2c", "sl": "#c07a44", "sh": "#e8b878",
        "ac1": "#f0a030", "ac2": "#ffd878", "or": "#ffd878",
        "glow": "#ffe9a8", "eye": "#2a1a12", "ink": "#180f10",
    },
    "foret": {
        "label": "FORÊT",
        "sol": ["#6fa84a", "#5d9440", "#4a7a34", "#3a6128"],
        "mur": ["#2e4a2a", "#1c3320", "#0f2010"],
        "sd": "#2a4423", "sm": "#47753a", "sl": "#6fa652", "sh": "#a8d078",
        "ac1": "#e8d040", "ac2": "#f4ea86", "or": "#d8e878",
        "glow": "#eaf6b0", "eye": "#101c10", "ink": "#0b160c",
    },
    "donjon": {
        "label": "DONJON",
        "sol": ["#5a5f58", "#4a4f4a", "#3a3f3a", "#2a2e2a"],
        "mur": ["#4a4a44", "#2a2a26", "#151513"],
        "sd": "#26261f", "sm": "#4a4a3e", "sl": "#78786a", "sh": "#a8a898",
        "ac1": "#f08a30", "ac2": "#ffb878", "or": "#c8d0c0",
        "glow": "#ffc890", "eye": "#101010", "ink": "#0c0e0c",
    },
    "void": {
        "label": "LE VOID",
        "sol": ["#3f3f80", "#32326c", "#252556", "#18183c"],
        "mur": ["#2a1a50", "#180e2e", "#0b0616"],
        "sd": "#22164a", "sm": "#4a2a88", "sl": "#7a5ac0", "sh": "#b096ff",
        "ac1": "#9a60ff", "ac2": "#c9a0ff", "or": "#7fa0ff",
        "glow": "#a8c0ff", "eye": "#a8c0ff", "ink": "#07050e",
    },
}

RARETE = {
    "Commune": "#b8b2aa",
    "Peu commune": "#6ade8a",
    "Rare": "#48c4f8",
    "Très rare": "#c084fc",
    "Épique": "#fb9236",
    "Légendaire": "#facc15",
}

UI = {
    "fond": "#0b0812",
    "panneau": "#1a1226",
    "panneau2": "#241834",
    "bord": "#4a3568",
    "or": "#ffcf6a",
    "texte": "#f2e9d8",
    "muet": "#9c8f7d",
    "rouge": "#c8483c",
    "vert": "#6ade8a",
}

B = 2  # taille du bloc pixel
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def _sn(v: float) -> int:
    return int(round(v / B)) * B


# --------------------------------------------------------------------------
# Sprites 14 x 16
# --------------------------------------------------------------------------

SPRITES = {
    "garde": [
        "...........a..", "...........a..", "....oooo...a..", "...ollllo..a..",
        "...olsslo..a..", "...oleelo..a..", "...olsSlo..a..", "....oooo...a..",
        "..ooommmooo.a.", ".oaAommmmoaaA.", ".oaAommmmoaaA.", "..oooddddooo..",
        "....oddddo....", "....od..do....", "...ood..doo...", "..oooo..oooo..",
    ],
    "officier": [
        "......gg......", ".....oggo.....", "....oooooo....", "...olllllho...",
        "...olsssslo...", "...oloeeolo...", "...olsSSslo...", "..ooossssooo..",
        ".oddoammmaoddo", ".oddoaAAaoddo.", ".oddoammmaoddo", "..oodddddddoo.",
        "....oddddo....", "....od..do....", "...ood..doo...", "..oooo..oooo..",
    ],
    "sorcier": [
        ".......h......", "......oho.....", ".....ohhho....", "....ohhhhho...",
        "...oooooooo...", "...olssslo..a.", "...oleeelo..A.", "...olsSslo..a.",
        "..ooommmmmoo..", ".oaaommmmmoaa.", ".oaaodmmmdoaa.", "..oooddddddoo.",
        "....oddddo....", "....od..do....", "...ood..doo...", "..oooo..oooo..",
    ],
    "monstre": [
        "..............", "...ooooooo....", "..olllllllo...", "..oleeelleo...",
        "..olsSSSslo...", "..oowowwwoo...", ".oommmmmmmoo..", "ommmmmmmmmmmo.",
        "odmmmmmmmmmddo", "odmmmmmmmmmddo", "oddmmmmmmmdddo", ".oooooooooooo.",
        "..od..od..od..", "..od..od..od..", ".ood.ood.ood..", "..o...o...o...",
    ],
    "moine": [
        "..............", "....oooooo....", "...oddddddo...", "..oddddddddo..",
        "..oddssssddo..", "..oddseesddo..", "..oddssssddo..", "..ooddmmddoo..",
        ".oodmmmmmmdoo.", ".odmmmmmmmmdo.", ".odmmmaammmdo.", ".odmmmmmmmmdo.",
        ".odmmmmmmmmdo.", ".odmmmmmmmmdo.", ".ooddmmmmdddoo", ".oooooooooooo.",
    ],
    "harponneur": [
        "...........a..", "..........aAa.", "...........a..", "...ooooooo.a..",
        "..odddddddoa..", "..oddssssdoa..", "..oddseesdoa..", "..oddssssdoa..",
        ".ooddmmmmddoo.", ".odmmmmmmmmdo.", ".odmmmammmmdo.", ".odmmmmmmmmdo.",
        ".odmmmmmmmmdo.", ".odmmmmmmmmdo.", ".ooddmmmmdddoo", ".oooooooooooo.",
    ],
    "heros": [
        "..g.g.g.......", "..ggggg....a..", "...oooooo..a..", "..olsssslo.a..",
        "..oleeello.a..", "..olsSSslo.a..", "..ooossssoooa.", ".oddoammmaoddo",
        ".oddoaAAaoddo.", ".oddoammmaoddo", "..oodddddddoo.", "....oddddo....",
        "....od..do....", "...ood..doo...", "..oooo..oooo..", "..............",
    ],
    "relique": [
        "..............", "....oooooo....", "...ohllllho...", "...ohaaaaho...",
        "...olaaaalo...", "...olaaaalo...", "....oaaaao....", "....oaaaao....",
        ".....oooo.....", "....ollllo....", "...olaaaalo...", "...olaaaalo...",
        "...olaaaalo...", "....ollllo....", "....oooooo....", "..............",
    ],
    "errant": [
        "..............", "....oooooo....", "...ollllllo...", "...olsssslo...",
        "...oleeelo...", "...olsSslo...", "..ooossssooo..", ".oodmmmmmmdoo.",
        ".odmmmmmmmmdo.", ".odmmmammmmdo.", ".odmmmmmmmmdo.", ".odmmmmmmmmdo.",
        "..oddddddddo..", "....od..do....", "...ood..doo...", "..oooo..oooo..",
    ],
}


# --------------------------------------------------------------------------
# Display
# --------------------------------------------------------------------------

class Display:
    LIGNES_ORDRE = ("siege", "distance", "corps_a_corps")
    LIGNES_LABELS = {"corps_a_corps": "MÊLÉE", "distance": "DISTANCE", "siege": "SIÈGE"}
    BIOME_LIGNE = {"siege": "donjon", "distance": "foret", "corps_a_corps": "ville"}

    def __init__(self, root, partie, on_jouer_carte=None, on_action=None,
                 on_nouvelle_partie=None, palette=None, police="Courier",
                 taille_police=10) -> None:
        self.root = root
        self.partie = partie
        self.on_jouer_carte = on_jouer_carte
        self.on_action = on_action
        self.on_nouvelle_partie = on_nouvelle_partie

        self.biome_actif = "void"
        self.palette = palette or {
            "px_bg": UI["fond"], "px_text": UI["texte"], "px_muted": UI["muet"],
        }
        self.police = police
        self.taille_police = taille_police

        self.carte_selectionnee = None
        self._zones_main = []
        self._zones_lignes = []
        self._carte_survolee = None

        self._drag_carte = None
        self._drag_origine = None
        self._ligne_cible_survol = None
        self._a_glisse = False

        self._cache_sprite: dict = {}
        self._cache_overlay: dict = {}

        self._fond_frames = []
        self._fond_chemin = None
        self._fond_visible = False
        self._fond_index = 0
        self._fond_delai = 90
        self._fond_job = None
        self._photo_fond = None
        self._item_fond = None
        self._fond_tk = None

        self._job_rendu = None

        self.frame_jeu = tk.Frame(self.root, bg=UI["fond"])
        self._construire_table_de_jeu()
        self.afficher_plateau()

    # -- palette ----------------------------------------------------------

    def _detecter_biome_actuel(self) -> str:
        nom = (getattr(getattr(self.partie, "joueur", None), "camp", None) or "")
        nom = (getattr(nom, "nom", "") or "").lower()
        if "vill" in nom:
            return "ville"
        if "for" in nom:
            return "foret"
        if "donjon" in nom:
            return "donjon"
        return "void"

    def _pal(self, cle=None) -> dict:
        return PALETTES_DA[cle or self.biome_actif]

    def _palette_carte(self, carte) -> str:
        biome = (getattr(carte, "biome", "") or "").lower()
        classe = (getattr(carte, "classe_entite", "") or "").lower()
        if "void" in biome or getattr(carte, "type_carte", "") == "relique":
            return "void"
        if "vill" in biome or "garde" in classe or "officier" in classe:
            return "ville"
        if "for" in biome or "sorci" in classe or "monstre" in classe:
            return "foret"
        if "donjon" in biome or "moine" in classe or "harponneur" in classe:
            return "donjon"
        return "void"

    def _rampe(self, biome: str) -> dict:
        p = PALETTES_DA[biome]
        return {
            "o": p["ink"], "d": p["sd"], "m": p["sm"], "l": p["sl"], "h": p["sh"],
            "s": PEAU, "S": PEAU_OMBRE, "e": p["eye"],
            "a": p["ac1"], "A": p["ac2"], "g": p["or"], "w": BLANC,
        }

    # -- primitives -------------------------------------------------------

    def _blk(self, c, x0, y0, x1, y1, color, tag="") -> None:
        x0, y0, x1, y1 = _sn(x0), _sn(y0), _sn(x1), _sn(y1)
        if x1 <= x0 or y1 <= y0:
            return
        c.create_rectangle(x0, y0, x1, y1, fill=color, outline="", width=0, tags=tag)

    def _grad(self, c, x0, y0, x1, y1, haut, bas, pas=6, tag="") -> None:
        x0, y0, x1, y1 = _sn(x0), _sn(y0), _sn(x1), _sn(y1)
        if y1 <= y0:
            return
        h = y1 - y0
        n = max(1, h // max(2, pas * B))
        for i in range(n):
            t = i / max(1, n - 1)
            c.create_rectangle(x0, y0 + i * (h / n), x1, y0 + (i + 1) * (h / n),
                               fill=_mix(haut, bas, t), outline="", width=0, tags=tag)

    def _biseau(self, c, x0, y0, x1, y1, clair, sombre, ep=2, tag="") -> None:
        self._blk(c, x0, y0, x1, y0 + ep, clair, tag)
        self._blk(c, x0, y0, x0 + ep, y1, clair, tag)
        self._blk(c, x0, y1 - ep, x1, y1, sombre, tag)
        self._blk(c, x1 - ep, y0, x1, y1, sombre, tag)

    def _grain(self, c, x0, y0, x1, y1, couleur, densite=0.14, graine=7, tag="") -> None:
        x0, y0, x1, y1 = _sn(x0), _sn(y0), _sn(x1), _sn(y1)
        rnd = random.Random(graine)
        nx = max(1, (x1 - x0) // B)
        ny = max(1, (y1 - y0) // B)
        for j in range(ny):
            for i in range(nx):
                if rnd.random() < densite:
                    c.create_rectangle(x0 + i * B, y0 + j * B,
                                       x0 + i * B + B, y0 + j * B + B,
                                       fill=couleur, outline="", width=0, tags=tag)

    def _dither(self, c, x0, y0, x1, y1, bas, haut, t, tag="") -> None:
        x0, y0, x1, y1 = _sn(x0), _sn(y0), _sn(x1), _sn(y1)
        for j, y in enumerate(range(y0, y1, B)):
            for i, x in enumerate(range(x0, x1, B)):
                if t > (BAYER[j % 4][i % 4] + 0.5) / 16.0:
                    c.create_rectangle(x, y, x + B, y + B, fill=haut,
                                       outline="", width=0, tags=tag)

    def _sprite_photo(self, nom: str, biome: str, zoom: int = 1):
        cle = (nom, biome, zoom)
        if cle in self._cache_sprite:
            return self._cache_sprite[cle]
        rows = SPRITES.get(nom) or SPRITES["errant"]
        rampe = self._rampe(biome)
        w = max(len(r) for r in rows)
        h = len(rows)
        img = tk.PhotoImage(width=w, height=h)
        for j, row in enumerate(rows):
            row = row.ljust(w, ".")
            i = 0
            while i < w:
                if row[i] == "." or row[i] not in rampe:
                    i += 1
                    continue
                k = i
                run = []
                while k < w and row[k] != "." and row[k] in rampe:
                    run.append(rampe[row[k]])
                    k += 1
                img.put("{" + " ".join(run) + "}", to=(i, j))
                i = k
        if zoom > 1:
            img = img.zoom(zoom)
        self._cache_sprite[cle] = img
        return img

    def _sprite(self, c, nom, biome, x, y, zoom=1, tag="") -> None:
        img = self._sprite_photo(nom, biome, zoom)
        c.create_image(_sn(x), _sn(y), image=img, anchor="nw", tags=tag)

    # -- fond image / gif -------------------------------------------------

    def definir_fond(self, chemin) -> None:
        self._arreter_anim()
        self._fond_frames = []
        self._fond_chemin = chemin
        self._fond_index = 0
        if not chemin or not os.path.exists(chemin):
            self._fond_visible = False
            self.afficher_plateau()
            return

        if _PIL:
            try:
                img = Image.open(chemin)
            except Exception:
                self._fond_visible = False
                self.afficher_plateau()
                return
            n = getattr(img, "n_frames", 1)
            if n > 1:
                self._fond_delai = max(40, int(img.info.get("duration", 90) or 90))
                for i in range(min(n, 150)):
                    img.seek(i)
                    self._fond_frames.append(img.convert("RGB").copy())
            else:
                self._fond_frames = [img.convert("RGB").copy()]
        else:
            try:
                self._fond_tk = tk.PhotoImage(file=chemin)
                self._fond_frames = [None]
            except Exception:
                self._fond_visible = False
                self.afficher_plateau()
                return

        self._fond_visible = True
        self.afficher_plateau()
        if len(self._fond_frames) > 1:
            self._fond_job = self.root.after(self._fond_delai, self._tick_anim)

    def charger_fond(self) -> None:
        chemin = filedialog.askopenfilename(
            title="Choisir un fond de plateau",
            filetypes=[("Images / GIF", "*.gif *.png *.jpg *.jpeg *.bmp *.webp"),
                       ("Tous les fichiers", "*.*")],
        )
        if chemin:
            self.definir_fond(chemin)

    def basculer_fond(self) -> None:
        if not self._fond_frames and not self._fond_tk:
            self.charger_fond()
            return
        self._fond_visible = not self._fond_visible
        self.afficher_plateau()
        if self._fond_visible and len(self._fond_frames) > 1 and self._fond_job is None:
            self._fond_job = self.root.after(self._fond_delai, self._tick_anim)
        self._maj_bouton_fond()

    def _arreter_anim(self) -> None:
        if self._fond_job is not None:
            try:
                self.root.after_cancel(self._fond_job)
            except Exception:
                pass
            self._fond_job = None

    def _tick_anim(self) -> None:
        self._fond_job = None
        if not self._fond_visible or len(self._fond_frames) < 2:
            return
        self._fond_index = (self._fond_index + 1) % len(self._fond_frames)
        if self._item_fond is not None:
            try:
                w = max(self.canvas_plateau.winfo_width(), 32)
                h = max(self.canvas_plateau.winfo_height(), 32)
                photo = self._adapter(self._fond_frames[self._fond_index], w, h)
                if photo is not None:
                    self._photo_fond = photo
                    self.canvas_plateau.itemconfig(self._item_fond, image=photo)
            except tk.TclError:
                pass
        self._fond_job = self.root.after(self._fond_delai, self._tick_anim)

    def _overlay(self, w, h):
        cle = (w, h)
        if cle in self._cache_overlay:
            return self._cache_overlay[cle]
        ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for y in range(0, h, 3):
            d.line([(0, y), (w, y)], fill=(0, 0, 0, 52), width=1)
        vig = Image.new("L", (40, 40), 0)
        ImageDraw.Draw(vig).ellipse((0, 0, 39, 39), fill=255)
        vig = vig.resize((w, h), Image.BILINEAR)
        noir = Image.new("RGBA", (w, h), (5, 4, 12, 255))
        noir.putalpha(vig.point(lambda v: int((255 - v) * 0.62)))
        ov = Image.alpha_composite(ov, noir)
        self._cache_overlay[cle] = ov
        return ov

    def _adapter(self, img, w, h):
        if not _PIL or img is None:
            return None
        iw, ih = img.size
        if iw < 1 or ih < 1:
            return None
        s = max(w / iw, h / ih)
        nw, nh = max(1, int(iw * s + 0.5)), max(1, int(ih * s + 0.5))
        resample = Image.NEAREST if s > 1.05 else Image.LANCZOS
        img = img.resize((nw, nh), resample)
        gx, gy = (nw - w) // 2, (nh - h) // 2
        img = img.crop((gx, gy, gx + w, gy + h)).convert("RGBA")
        scrim = Image.new("RGBA", (w, h), (10, 8, 20, 255))
        img = Image.blend(img, scrim, 0.52)
        img = Image.alpha_composite(img, self._overlay(w, h))
        return ImageTk.PhotoImage(img.convert("RGB"))

    def _poser_fond(self, w, h) -> None:
        self._item_fond = None
        if not self._fond_visible:
            return
        if _PIL and self._fond_frames:
            photo = self._adapter(self._fond_frames[self._fond_index % len(self._fond_frames)], w, h)
            if photo is not None:
                self._photo_fond = photo
                self._item_fond = self.canvas_plateau.create_image(
                    0, 0, anchor="nw", image=photo, tags="fond")
                self.canvas_plateau.tag_lower("fond")
        elif self._fond_tk is not None:
            self._item_fond = self.canvas_plateau.create_image(
                w // 2, h // 2, anchor="center", image=self._fond_tk, tags="fond")
            self.canvas_plateau.tag_lower("fond")

    # -- construction -----------------------------------------------------

    def _bouton(self, parent, texte, fond, encre, commande, cote=tk.LEFT, marge=8):
        b = tk.Button(parent, text=texte, bg=fond, fg=encre,
                      activebackground=_eclair(fond, 0.22), activeforeground=encre,
                      font=(self.police, self.taille_police, "bold"),
                      relief=tk.FLAT, bd=0, padx=12, pady=7, cursor="hand2",
                      command=commande)
        b.pack(side=cote, padx=(0, marge))
        return b

    def _construire_table_de_jeu(self) -> None:
        da = self._pal("void")

        table = tk.Frame(self.frame_jeu, bg=UI["fond"])
        table.pack(fill=tk.BOTH, expand=True)

        self.canvas_plateau = tk.Canvas(table, bg=da["ink"], highlightthickness=0)
        self.canvas_plateau.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        inspecteur = tk.Frame(table, width=272, bg=UI["panneau"],
                              highlightbackground=da["ac1"], highlightthickness=2)
        inspecteur.pack(side=tk.RIGHT, fill=tk.Y)
        inspecteur.pack_propagate(False)

        tk.Label(inspecteur, text="DÉTAILS & EFFETS", bg=UI["panneau"], fg=da["ac2"],
                 font=(self.police, self.taille_police, "bold"),
                 pady=6).pack(anchor="w", padx=10)

        self.canvas_apercu = tk.Canvas(inspecteur, width=152, height=210,
                                       bg=da["ink"], highlightbackground=da["mur"][1],
                                       highlightthickness=2)
        self.canvas_apercu.pack(pady=(0, 8))

        self.lbl_details = tk.Label(
            inspecteur, text="Sélectionnez ou glissez une carte.",
            bg=UI["panneau"], fg=UI["muet"], wraplength=248, justify="left",
            font=(self.police, self.taille_police - 1), anchor="nw")
        self.lbl_details.pack(anchor="w", fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self.canvas_main = tk.Canvas(self.frame_jeu, height=176, bg=UI["panneau"],
                                     highlightbackground=da["mur"][1], highlightthickness=2)
        self.canvas_main.pack(fill=tk.X, pady=(6, 6))
        self.canvas_main.bind("<Motion>", self._survol_main)
        self.canvas_main.bind("<Leave>", self._quitter_main)
        self.canvas_main.bind("<ButtonPress-1>", self._debut_drag)
        self.canvas_main.bind("<B1-Motion>", self._mouvement_drag)
        self.canvas_main.bind("<ButtonRelease-1>", self._fin_drag)

        self.canvas_drag = tk.Canvas(self.root, width=88, height=124, bg=UI["panneau"],
                                     highlightthickness=0)

        barre = tk.Frame(self.frame_jeu, bg=UI["fond"])
        barre.pack(fill=tk.X)

        self.btn_jouer = self._bouton(barre, "JOUER LA CARTE", PALETTES_DA["ville"]["ac1"],
                                      INK, self._declencher_jouer)
        self.btn_chef = self._bouton(barre, "POUVOIR DU CHEF", PALETTES_DA["void"]["mur"][0],
                                     PALETTES_DA["void"]["sh"], lambda: self._declencher_action("utiliser_chef"))
        self.btn_menu = self._bouton(barre, "FACTIONS", PALETTES_DA["donjon"]["mur"][0],
                                     UI["texte"], self._declencher_menu)
        self.btn_fond = self._bouton(barre, "FOND…", PALETTES_DA["foret"]["mur"][0],
                                     PALETTES_DA["foret"]["sh"], self.charger_fond)
        self.btn_fond_off = self._bouton(barre, "×", PALETTES_DA["donjon"]["mur"][2],
                                         UI["muet"], self.basculer_fond, marge=0)

        self.btn_passer = tk.Button(
            barre, text="PASSER LA MANCHE", bg=PALETTES_DA["ville"]["mur"][0],
            fg=UI["texte"], activebackground=PALETTES_DA["ville"]["mur"][1],
            activeforeground=UI["texte"], font=(self.police, self.taille_police, "bold"),
            relief=tk.FLAT, bd=0, padx=16, pady=7, cursor="hand2",
            command=lambda: self._declencher_action("passer"))
        self.btn_passer.pack(side=tk.RIGHT)

        self.canvas_plateau.bind("<Configure>", lambda _e: self._planifier_plateau())
        self.canvas_main.bind("<Configure>", lambda _e: self.afficher_main())
        self.root.bind("<Escape>", lambda _e: self._annuler_drag())

    def _maj_bouton_fond(self) -> None:
        actif = self._fond_visible
        self.btn_fond_off.config(
            text="×" if actif else "○",
            bg=PALETTES_DA["ville"]["mur"][0] if actif else PALETTES_DA["donjon"]["mur"][2],
            fg=UI["texte"] if actif else UI["muet"])

    # -- rendu carte ------------------------------------------------------

    def _dessiner_carte(self, c, carte, x, y, w=76, h=112, sel=False, survol=False) -> None:
        biome = self._palette_carte(carte)
        p = PALETTES_DA[biome]
        rarete = getattr(carte, "rarete", "Commune")
        col_rar = RARETE.get(rarete, p["ac1"])
        ep = 3 if sel else 2

        self._blk(c, x + 3, y + 3, x + w + 3, y + h + 3, INK)
        if sel:
            self._blk(c, x - 3, y - 3, x + w + 3, y + h + 3, p["glow"])

        self._grad(c, x, y, x + w, y + h,
                   p["mur"][0] if not sel else p["sl"], p["mur"][2], pas=4)
        self._grain(c, x, y, x + w, y + h, p["mur"][2], 0.10, graine=hash(carte.nom) % 999)
        self._biseau(c, x, y, x + w, y + h, _eclair(p["mur"][0], 0.3), p["ink"], 2)
        c.create_rectangle(_sn(x), _sn(y), _sn(x + w), _sn(y + h),
                           outline=col_rar, width=ep)

        # gemme de rareté
        gx, gy = x + 7, y + 7
        self._blk(c, gx + B, gy, gx + 2 * B, gy + B, col_rar)
        self._blk(c, gx, gy + B, gx + 3 * B, gy + 2 * B, col_rar)
        self._blk(c, gx + B, gy + 2 * B, gx + 2 * B, gy + 3 * B, col_rar)
        self._blk(c, gx + B, gy + B, gx + 2 * B, gy + 2 * B, _eclair(col_rar, 0.5))

        # badge de force
        bw = 20
        bx, by = x + w - bw - 4, y + 4
        self._blk(c, bx, by, bx + bw, by + bw, INK)
        self._biseau(c, bx, by, bx + bw, by + bw, p["mur"][0], p["ink"], 2)
        if carte.type_carte == "heros":
            txt, col = "★", p["glow"]
        elif carte.type_carte in ("meteo", "cor", "temps_clair"):
            txt, col = "✦", p["glow"]
        else:
            txt = str(carte.force_actuelle)
            col = UI["texte"]
            if carte.force_actuelle > carte.force_base:
                col = PALETTES_DA["foret"]["sh"]
            elif carte.force_actuelle < carte.force_base:
                col = PALETTES_DA["ville"]["ac2"]
        c.create_text(_sn(bx + bw / 2), _sn(by + bw / 2), text=txt, fill=col,
                      font=(self.police, 10, "bold"))

        # vignette portrait
        px0, py0 = x + 6, y + 26
        px1, py1 = x + w - 6, y + h - 34
        if py1 > py0 + 12:
            self._blk(c, px0, py0, px1, py1, p["ink"])
            self._dither(c, px0, py0, px1, py1, p["ink"], p["mur"][1], 0.55)
            c.create_rectangle(_sn(px0), _sn(py0), _sn(px1), _sn(py1),
                               outline=p["sd"], width=1)
            nom_sprite = self._sprite_pour(carte)
            sp_w, sp_h = 14 * B, 16 * B
            self._sprite(c, nom_sprite, (px0 + px1 - sp_w) / 2, py1 - sp_h - B, biome)

        # plaque de nom
        self._blk(c, x + 4, y + h - 30, x + w - 4, y + h - 14, INK)
        c.create_text(_sn(x + w / 2), _sn(y + h - 22), text=carte.nom,
                      fill=UI["texte"], font=(self.police, 7, "bold"),
                      width=_sn(w - 12))

        bas = (getattr(carte, "classe_entite", "") or carte.type_carte).upper()
        c.create_text(_sn(x + w / 2), _sn(y + h - 7), text=bas[:12],
                      fill=col_rar, font=(self.police, 6, "bold"))

    def _sprite_pour(self, carte) -> str:
        classe = (getattr(carte, "classe_entite", "") or "").lower()
        if carte.type_carte == "heros":
            return "heros"
        if carte.type_carte == "relique":
            return "relique"
        if "sorci" in classe:
            return "sorcier"
        if "monstre" in classe or "bete" in classe or "bête" in classe:
            return "monstre"
        if "garde" in classe:
            return "garde"
        if "officier" in classe or "chef" in classe:
            return "officier"
        if "moine" in classe:
            return "moine"
        if "harpon" in classe:
            return "harponneur"
        return "errant"

    # -- plateau ----------------------------------------------------------

    def _lignes_valides(self, carte) -> set:
        if carte is None:
            return set()
        if carte.type_carte in ("temps_clair", "cor"):
            return set(self.partie.plateau.LIGNES)
        if carte.ligne == "polyvalent":
            return {"corps_a_corps", "distance"}
        if carte.ligne in self.partie.plateau.LIGNES:
            return {carte.ligne}
        return {"corps_a_corps"}

    def _formater_gemmes(self, n: int) -> str:
        return "◆" * max(0, n) + "◇" * max(0, 2 - n)

    def _planifier_plateau(self) -> None:
        if self._job_rendu is not None:
            try:
                self.root.after_cancel(self._job_rendu)
            except Exception:
                pass
        self._job_rendu = self.root.after(25, self._rendre_plateau_differe)

    def _rendre_plateau_differe(self) -> None:
        self._job_rendu = None
        self.afficher_plateau()

    def afficher_plateau(self) -> None:
        p = self.partie
        c = self.canvas_plateau
        c.delete("all")
        self._zones_lignes.clear()
        self._item_fond = None

        w = max(c.winfo_width(), 560)
        h = max(c.winfo_height(), 340)

        self._poser_fond(w, h)
        if not self._fond_visible:
            da = self._pal()
            self._grad(c, 0, 0, w, h, da["mur"][0], da["ink"], pas=10)
            self._grain(c, 0, 0, w, h, da["ink"], 0.10, graine=3)

        hud = 40
        self._grad(c, 0, 0, w, hud, PALETTES_DA["void"]["mur"][0], PALETTES_DA["void"]["ink"], pas=4)
        self._biseau(c, 0, 0, w, hud, PALETTES_DA["void"]["mur"][1],
                     PALETTES_DA["void"]["ink"], 2)
        c.create_line(0, hud, w, hud, fill=PALETTES_DA["void"]["ac1"], width=2)

        # plaques de score
        self._blk(c, 8, 6, 8 + 320, hud - 8, PALETTES_DA["void"]["ink"])
        c.create_text(16, hud / 2,
                      anchor="w",
                      text=f"{p.joueur.nom.upper()}  {p.joueur.score_manche}  "
                           f"{self._formater_gemmes(p.joueur.gemmes)}",
                      fill=UI["texte"], font=(self.police, 10, "bold"))
        c.create_text(16 + 330, hud / 2, anchor="w", text="VS",
                      fill=UI["muet"], font=(self.police, 9, "bold"))
        c.create_text(16 + 356, hud / 2, anchor="w",
                      text=f"{p.adversaire.nom.upper()}  {p.adversaire.score_manche}  "
                           f"{self._formater_gemmes(p.adversaire.gemmes)}",
                      fill=PALETTES_DA["ville"]["ac2"], font=(self.police, 10, "bold"))

        if p.etat_partie == "terminee":
            tour = f"VAINQUEUR : {p.vainqueur.nom.upper() if p.vainqueur else 'ÉGALITÉ'}"
            col_tour = PALETTES_DA["ville"]["ac2"]
        else:
            tour = f"TOUR : {p.joueur_actif.nom.upper()}"
            col_tour = (PALETTES_DA["foret"]["sh"] if p.joueur_actif == p.joueur
                        else PALETTES_DA["ville"]["ac1"])
        c.create_text(w - 14, hud / 2, anchor="e", text=tour,
                      fill=col_tour, font=(self.police, 10, "bold"))

        cibles = self._lignes_valides(self._drag_carte) if self._a_glisse else set()
        rangees = ([("adversaire", l) for l in self.LIGNES_ORDRE]
                   + [("joueur", l) for l in reversed(self.LIGNES_ORDRE)])
        h_jeu = max(140.0, h - hud)
        hr = h_jeu / len(rangees)
        temp = getattr(p, "temperature", 14)

        for idx, (camp, ligne) in enumerate(rangees):
            y0 = hud + idx * hr
            y1 = y0 + hr
            p_l = PALETTES_DA[self.BIOME_LIGNE[ligne]]

            survol = (camp == "joueur" and ligne == self._ligne_cible_survol)
            dispo = (camp == "joueur" and ligne in cibles)

            self._grad(c, 0, y0, w, y1,
                       p_l["sol"][0] if camp == "joueur" else p_l["sol"][2],
                       p_l["sol"][3] if camp == "joueur" else p_l["mur"][2], pas=5)
            self._grain(c, 140, y0, w, y1, p_l["sol"][3], 0.09, graine=idx * 31 + 5)

            # dalles
            for yy in range(int(y0) + 14, int(y1), 26):
                c.create_line(0, _sn(yy), w, _sn(yy), fill=_assombri(p_l["sol"][3], 0.25))

            bord = p_l["ac2"] if survol else (p_l["ac1"] if dispo else INK)
            c.create_rectangle(0, _sn(y0), w, _sn(y1), outline=bord,
                               width=3 if survol else (2 if dispo else 1))

            if idx == 2:
                c.create_line(0, y1, w, y1, fill=PALETTES_DA["void"]["ac1"], width=2)

            obj = p.adversaire if camp == "adversaire" else p.joueur
            try:
                score = p.plateau.score_ligne(obj, ligne, p.joueur, temperature=temp)
            except TypeError:
                score = p.plateau.score_ligne(obj, ligne, p.joueur)

            # plaque latérale
            self._blk(c, 0, y0, 148, y1, p_l["ink"])
            self._grad(c, 0, y0, 148, y1, p_l["mur"][0], p_l["mur"][2], pas=4)
            self._biseau(c, 0, y0, 148, y1, _eclair(p_l["mur"][0], 0.22), p_l["ink"], 2)
            c.create_text(12, y0 + hr * 0.28, anchor="w", text=self.LIGNES_LABELS[ligne],
                          fill=p_l["glow"], font=(self.police, 9, "bold"))
            c.create_text(12, y0 + hr * 0.66, anchor="w", text=f"PTS {score}",
                          fill=p_l["ac1"] if score > 0 else UI["muet"],
                          font=(self.police, 10, "bold"))

            tags = []
            if p.plateau.meteos_actives.get(ligne):
                tags.append("❄")
            if p.plateau.cors_actifs.get(ligne):
                tags.append("✦x2")
            if tags:
                c.create_text(140, y0 + hr * 0.66, anchor="e", text=" ".join(tags),
                              fill=p_l["glow"], font=(self.police, 8, "bold"))

            if camp == "joueur":
                self._zones_lignes.append((0, y0, w, y1, ligne))

            cartes = (p.plateau.lignes_adversaire[ligne] if camp == "adversaire"
                      else p.plateau.lignes_joueur[ligne])
            cw, ch = 56, min(int(hr) - 10, 82)
            xc = 158
            yc = y0 + (hr - ch) / 2
            for carte in cartes:
                if xc + cw > w - 10:
                    break
                self._dessiner_carte(c, carte, xc, yc, cw, ch)
                xc += cw + 7

            if survol:
                c.create_text(w - 16, (y0 + y1) / 2, anchor="e", text="DÉPOSER ICI",
                              fill=p_l["ac2"], font=(self.police, 10, "bold"))

        self._mettre_a_jour_boutons()
        self._maj_bouton_fond()

    # -- main -------------------------------------------------------------

    def afficher_main(self) -> None:
        c = self.canvas_main
        c.delete("all")
        self._zones_main.clear()

        main = self.partie.joueur.main
        if self.carte_selectionnee not in main:
            self.carte_selectionnee = main[0] if main else None

        w = max(c.winfo_width(), 560)
        h = max(c.winfo_height(), 176)
        da = self._pal()
        self._grad(c, 0, 0, w, h, da["mur"][1], da["ink"], pas=6)

        c.create_text(12, 14, anchor="w",
                      text=f"MAIN  {len(main)}   —   CLIC POUR CHOISIR, GLISSER SUR UNE LIGNE",
                      fill=da["glow"], font=(self.police, 9, "bold"))

        if not main:
            c.create_text(w / 2, h / 2 + 10, text="Plus de cartes — passez la manche.",
                          fill=UI["muet"], font=(self.police, 10, "bold"))
            self._afficher_apercu(None)
            self._mettre_a_jour_boutons()
            return

        cw, ch, esp = 78, 116, 12
        total = len(main) * cw + (len(main) - 1) * esp
        x0 = max(12, (w - total) / 2)

        for i, carte in enumerate(main):
            if self._a_glisse and carte is self._drag_carte:
                continue
            sel = carte is self.carte_selectionnee
            surv = carte is self._carte_survolee
            x = x0 + i * (cw + esp)
            y = 26 if (sel or surv) else 36
            self._dessiner_carte(c, carte, x, y, cw, ch, sel=sel, survol=surv)
            self._zones_main.append((x, y, x + cw, y + ch, carte))

        self._afficher_apercu(self.carte_selectionnee)
        self._mettre_a_jour_boutons()

    def _afficher_apercu(self, carte) -> None:
        c = self.canvas_apercu
        c.delete("all")
        da = self._pal()
        self._grad(c, 0, 0, 152, 210, da["mur"][1], da["ink"], pas=8)
        self._grain(c, 0, 0, 152, 210, da["ink"], 0.12, graine=11)

        if carte is None:
            self.lbl_details.config(text="Aucune carte sélectionnée.", fg=UI["muet"])
            return

        biome = self._palette_carte(carte)
        p = PALETTES_DA[biome]
        col_rar = RARETE.get(getattr(carte, "rarete", "Commune"), p["ac1"])

        cx, cy = 36, 16
        self._blk(c, cx - 3, cy - 3, cx + 83, cy + 155, INK)
        self._grad(c, cx, cy, cx + 80, cy + 152, p["mur"][0], p["mur"][2], pas=4)
        self._biseau(c, cx, cy, cx + 80, cy + 152, _eclair(p["mur"][0], 0.3), p["ink"], 2)
        c.create_rectangle(_sn(cx), _sn(cy), _sn(cx + 80), _sn(cy + 152),
                           outline=col_rar, width=3)

        self._blk(c, cx + 6, cy + 8, cx + 74, cy + 108, p["ink"])
        self._dither(c, cx + 6, cy + 8, cx + 74, cy + 108, p["ink"], p["mur"][1], 0.5)
        self._sprite(c, self._sprite_pour(carte), biome, cx + 19, cy + 60, zoom=3)

        self._blk(c, cx + 5, cy + 114, cx + 75, cy + 138, INK)
        c.create_text(_sn(cx + 40), _sn(cy + 126), text=carte.nom, fill=UI["texte"],
                      font=(self.police, 8, "bold"), width=_sn(66))
        c.create_text(_sn(cx + 40), _sn(cy + 145),
                      text=(getattr(carte, "classe_entite", "") or carte.type_carte).upper()[:14],
                      fill=col_rar, font=(self.police, 7, "bold"))

        s = getattr(carte, "stats_rpg", {}) or {}
        lignes = [
            f"POINTS : {carte.force_actuelle} (base {carte.force_base})",
            f"EFFET : {carte.capacite or 'Aucun'}",
            f"{(getattr(carte, 'texte_effet', '') or '').strip() or '—'}",
            f"RARETÉ : {getattr(carte, 'rarete', 'Commune')}",
            f"PV {s.get('PV', 0)}  MANA {s.get('Mana', 0)}  FOR {s.get('FOR', 0)}",
            f"RES {s.get('RES', 0)}  INT {s.get('INT', 0)}  DEX {s.get('DEX', 0)}  AGI {s.get('AGI', 0)}",
        ]
        self.lbl_details.config(text="\n".join(lignes), fg=UI["texte"])

    # -- boutons ----------------------------------------------------------

    def _mettre_a_jour_boutons(self) -> None:
        actif = (self.partie.joueur_actif == self.partie.joueur
                 and self.partie.etat_partie == "en_cours")
        self.btn_jouer.config(state=tk.NORMAL if (actif and self.carte_selectionnee) else tk.DISABLED)
        chef = actif and not self.partie.joueur.pouvoir_chef_utilise and self.partie.joueur.chef is not None
        self.btn_chef.config(state=tk.NORMAL if chef else tk.DISABLED)
        self.btn_passer.config(state=tk.NORMAL if actif else tk.DISABLED)

    # -- interaction ------------------------------------------------------

    def _carte_sous(self, x, y):
        for x0, y0, x1, y1, carte in reversed(self._zones_main):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return carte
        return None

    def _survol_main(self, e) -> None:
        if self._a_glisse:
            return
        carte = self._carte_sous(e.x, e.y)
        if carte is not self._carte_survolee:
            self._carte_survolee = carte
            self.afficher_main()
            if carte is not None:
                self._afficher_apercu(carte)

    def _quitter_main(self, _e) -> None:
        if not self._a_glisse and self._carte_survolee is not None:
            self._carte_survolee = None
            self.afficher_main()

    def _debut_drag(self, e) -> None:
        carte = self._carte_sous(e.x, e.y)
        if carte is None:
            return
        self.carte_selectionnee = carte
        self._drag_carte = carte
        self._drag_origine = (e.x_root, e.y_root)
        self._a_glisse = False
        self.afficher_main()
        self._afficher_apercu(carte)

    def _mouvement_drag(self, e) -> None:
        if self._drag_carte is None:
            return
        if not (self.partie.joueur_actif == self.partie.joueur
                and self.partie.etat_partie == "en_cours"):
            return

        if not self._a_glisse and (abs(e.x_root - self._drag_origine[0]) > 8
                                   or abs(e.y_root - self._drag_origine[1]) > 8):
            self._a_glisse = True
            self.afficher_main()
            self.afficher_plateau()

        if not self._a_glisse:
            return

        self.canvas_drag.delete("all")
        self._dessiner_carte(self.canvas_drag, self._drag_carte, 4, 4, 80, 116, sel=True)
        self.canvas_drag.place(x=e.x_root - self.root.winfo_rootx() - 44,
                               y=e.y_root - self.root.winfo_rooty() - 62)

        px = e.x_root - self.canvas_plateau.winfo_rootx()
        py = e.y_root - self.canvas_plateau.winfo_rooty()
        cible = None
        valides = self._lignes_valides(self._drag_carte)
        for x0, y0, x1, y1, ligne in self._zones_lignes:
            if x0 <= px <= x1 and y0 <= py <= y1 and ligne in valides:
                cible = ligne
                break
        if cible != self._ligne_cible_survol:
            self._ligne_cible_survol = cible
            self.afficher_plateau()

    def _fin_drag(self, _e) -> None:
        if self._drag_carte is None:
            return
        carte = self._drag_carte
        ligne = self._ligne_cible_survol
        glisse = self._a_glisse

        self.canvas_drag.place_forget()
        self._drag_carte = None
        self._drag_origine = None
        self._ligne_cible_survol = None
        self._a_glisse = False

        if glisse and ligne and self.on_jouer_carte:
            self.carte_selectionnee = None
            self.on_jouer_carte(carte, ligne_choisie=ligne)
        else:
            self.rafraichir()

    def _annuler_drag(self) -> None:
        if self._drag_carte is None:
            return
        self.canvas_drag.place_forget()
        self._drag_carte = None
        self._a_glisse = False
        self._ligne_cible_survol = None
        self.rafraichir()

    # -- dialogues --------------------------------------------------------

    def demander_ligne(self, carte) -> str:
        dispo = (["corps_a_corps", "distance", "siege"]
                 if carte.type_carte in ("cor", "temps_clair")
                 else ["corps_a_corps", "distance"])
        choix = {"ligne": dispo[0]}
        da = self._pal()

        pop = tk.Toplevel(self.root)
        pop.title("Choix de ligne")
        pop.configure(bg=UI["panneau"])
        pop.transient(self.root)
        pop.grab_set()
        pop.resizable(False, False)

        tk.Label(pop, text=f"DÉPLOYER {carte.nom.upper()}", bg=UI["panneau"],
                 fg=da["glow"], font=(self.police, self.taille_police, "bold"),
                 padx=18, pady=12).pack()

        barre = tk.Frame(pop, bg=UI["panneau"])
        barre.pack(padx=12, pady=(0, 14))

        def choisir(val):
            choix["ligne"] = val
            pop.destroy()

        for l in dispo:
            tk.Button(barre, text=self.LIGNES_LABELS[l], bg=da["mur"][0], fg=UI["texte"],
                      activebackground=da["ac1"], activeforeground=INK,
                      font=(self.police, self.taille_police, "bold"),
                      relief=tk.FLAT, bd=0, padx=16, pady=8, cursor="hand2",
                      command=lambda v=l: choisir(v)).pack(side=tk.LEFT, padx=5)

        self.root.wait_window(pop)
        return choix["ligne"]

    # -- callbacks --------------------------------------------------------

    def _declencher_jouer(self) -> None:
        if self.carte_selectionnee and self.on_jouer_carte:
            carte = self.carte_selectionnee
            self.carte_selectionnee = None
            self.on_jouer_carte(carte, ligne_choisie=None)

    def _declencher_action(self, action) -> None:
        if self.on_action:
            self.on_action(action)

    def _declencher_menu(self) -> None:
        if self.on_nouvelle_partie:
            self.on_nouvelle_partie()

    def afficher_actions(self) -> None:
        self._mettre_a_jour_boutons()

    # -- cycle de vie -----------------------------------------------------

    def afficher_vue(self) -> None:
        self.biome_actif = self._detecter_biome_actuel()
        self.frame_jeu.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        self.rafraichir()

    def masquer_vue(self) -> None:
        self.frame_jeu.pack_forget()

    def rafraichir(self) -> None:
        self.biome_actif = self._detecter_biome_actuel()
        self.afficher_plateau()
        self.afficher_main()

    def detruire(self) -> None:
        self._arreter_anim()