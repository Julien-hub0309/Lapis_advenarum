"""Fenêtre principale Void Punk — écran de faction pixel art + table de jeu."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog

from src.display import (
    B, INK, PALETTES_DA, SPRITES, UI,
    _assombri, _eclair, _hex, _mix, _sn,
    Display,
)


def _biome_depuis_nom(nom: str) -> str:
    n = (nom or "").lower()
    if "vill" in n:
        return "ville"
    if "for" in n:
        return "foret"
    if "donjon" in n:
        return "donjon"
    return "void"


def _sprite_depuis_classe(carte) -> str:
    if carte is None:
        return "heros"
    classe = (getattr(carte, "classe_entite", "") or "").lower()
    if getattr(carte, "type_carte", "") == "heros":
        return "heros"
    for cle, sprite in (
        ("sorci", "sorcier"), ("monstre", "monstre"), ("bete", "monstre"),
        ("bête", "monstre"), ("officier", "officier"), ("garde", "garde"),
        ("moine", "moine"), ("harpon", "harponneur"),
    ):
        if cle in classe:
            return sprite
    return "errant"


class Ui:
    def __init__(self, partie, factions_disponibles=None, on_demarrer_faction=None) -> None:
        self.partie = partie
        self.factions_disponibles = factions_disponibles or []
        self.on_demarrer_faction = on_demarrer_faction
        self._job_ia = None

        self.root = tk.Tk()
        self.root.title("VOID PUNK — JEU DE CARTES")
        self.root.geometry("1180x800")
        self.root.minsize(980, 700)
        self.root.configure(bg=UI["fond"])
        self.root.protocol("WM_DELETE_WINDOW", self._fermer)

        self.police = "Courier"
        self.taille_police = 10

        self.palette_couleurs = {
            "px_bg": UI["fond"],
            "px_text": UI["texte"],
            "px_muted": UI["muet"],
        }

        self.ecran_actuel = "selection_faction" if self.factions_disponibles else "partie"

        self._cache_sprite: dict = {}
        self._zones_factions: list = []
        self._faction_survolee = None
        self._job_menu = None

        self.frame_menu = tk.Frame(self.root, bg=UI["fond"])
        self._construire_ecran_faction()

        self.display = Display(
            self.root,
            self.partie,
            on_jouer_carte=self._jouer_carte_depuis_ui,
            on_action=self.action_selectionnee,
            on_nouvelle_partie=self.afficher_ecran_faction,
            palette=self.palette_couleurs,
            police=self.police,
            taille_police=self.taille_police,
        )

        if self.ecran_actuel == "selection_faction":
            self.afficher_ecran_faction()
        else:
            self.afficher_ecran_partie()

    # -- primitives -------------------------------------------------------

    def _blk(self, c, x0, y0, x1, y1, color, tag="") -> None:
        x0, y0, x1, y1 = _sn(x0), _sn(y0), _sn(x1), _sn(y1)
        if x1 <= x0 or y1 <= y0:
            return
        c.create_rectangle(x0, y0, x1, y1, fill=color, outline="", width=0, tags=tag)

    def _grad(self, c, x0, y0, x1, y1, haut, bas, pas=8, tag="") -> None:
        x0, y0, x1, y1 = _sn(x0), _sn(y0), _sn(x1), _sn(y1)
        if y1 <= y0:
            return
        h = y1 - y0
        n = max(1, h // max(2, pas * B))
        for i in range(n):
            c.create_rectangle(x0, y0 + i * (h / n), x1, y0 + (i + 1) * (h / n),
                               fill=_mix(haut, bas, i / max(1, n - 1)),
                               outline="", width=0, tags=tag)

    def _biseau(self, c, x0, y0, x1, y1, clair, sombre, ep=2, tag="") -> None:
        self._blk(c, x0, y0, x1, y0 + ep, clair, tag)
        self._blk(c, x0, y0, x0 + ep, y1, clair, tag)
        self._blk(c, x0, y1 - ep, x1, y1, sombre, tag)
        self._blk(c, x1 - ep, y0, x1, y1, sombre, tag)

    def _dither(self, c, x0, y0, x1, y1, bas, haut, t, tag="") -> None:
        from src.display import BAYER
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
        p = PALETTES_DA[biome]
        rampe = {
            "o": p["ink"], "d": p["sd"], "m": p["sm"], "l": p["sl"], "h": p["sh"],
            "s": "#e8c29c", "S": "#b08462", "e": p["eye"],
            "a": p["ac1"], "A": p["ac2"], "g": p["or"], "w": "#f6f4e8",
        }
        rows = SPRITES.get(nom) or SPRITES["errant"]
        w = max(len(r) for r in rows)
        img = tk.PhotoImage(width=w, height=len(rows))
        for j, row in enumerate(rows):
            row = row.ljust(w, ".")
            i = 0
            while i < w:
                if row[i] == "." or row[i] not in rampe:
                    i += 1
                    continue
                k, run = i, []
                while k < w and row[k] != "." and row[k] in rampe:
                    run.append(rampe[row[k]])
                    k += 1
                img.put("{" + " ".join(run) + "}", to=(i, j))
                i = k
        if zoom > 1:
            img = img.zoom(zoom)
        self._cache_sprite[cle] = img
        return img

    def _sprite(self, c, nom, biome, x, y, zoom=1) -> None:
        c.create_image(_sn(x), _sn(y), image=self._sprite_photo(nom, biome, zoom), anchor="nw")

    def _bouton(self, parent, texte, fond, encre, commande, cote=tk.LEFT, marge=8):
        b = tk.Button(parent, text=texte, bg=fond, fg=encre,
                      activebackground=_eclair(fond, 0.22), activeforeground=encre,
                      font=(self.police, self.taille_police, "bold"),
                      relief=tk.FLAT, bd=0, padx=14, pady=8, cursor="hand2",
                      command=commande)
        b.pack(side=cote, padx=(0, marge))
        return b

    # -- écran de faction -------------------------------------------------

    def _construire_ecran_faction(self) -> None:
        self.canvas_menu = tk.Canvas(self.frame_menu, bg=UI["fond"], highlightthickness=0)
        self.canvas_menu.pack(fill=tk.BOTH, expand=True)
        self.canvas_menu.bind("<Configure>", lambda _e: self._planifier_menu())
        self.canvas_menu.bind("<Motion>", self._survol_faction)
        self.canvas_menu.bind("<Button-1>", self._clic_faction)

        barre = tk.Frame(self.frame_menu, bg=UI["fond"])
        barre.pack(fill=tk.X, pady=(0, 10), padx=14)

        self._bouton(barre, "FOND DU PLATEAU…", PALETTES_DA["foret"]["mur"][0],
                     PALETTES_DA["foret"]["sh"], self._choisir_fond)
        self._bouton(barre, "EFFACER LE FOND", PALETTES_DA["donjon"]["mur"][0],
                     UI["texte"], lambda: self.display.definir_fond(None))
        self._bouton(barre, "QUITTER", PALETTES_DA["ville"]["mur"][0],
                     UI["texte"], self._fermer, cote=tk.RIGHT, marge=0)

    def _planifier_menu(self) -> None:
        if self._job_menu is not None:
            try:
                self.root.after_cancel(self._job_menu)
            except Exception:
                pass
        self._job_menu = self.root.after(25, self._dessiner_ecran_faction)

    def _dessiner_ecran_faction(self) -> None:
        self._job_menu = None
        c = self.canvas_menu
        c.delete("all")
        self._zones_factions.clear()

        w = max(c.winfo_width(), 900)
        h = max(c.winfo_height(), 560)
        void = PALETTES_DA["void"]

        self._grad(c, 0, 0, w, h, void["mur"][0], void["ink"], pas=12)
        self._dither(c, 0, 0, w, h, void["ink"], void["mur"][1], 0.35)
        c.create_line(0, _sn(h * 0.22), w, _sn(h * 0.22), fill=void["ac1"])

        c.create_text(w / 2, 58, text="VOID PUNK", fill=void["glow"],
                      font=(self.police, 26, "bold"))
        c.create_text(w / 2, 92, text="— JEU DE CARTES —", fill=void["ac2"],
                      font=(self.police, 10, "bold"))
        c.create_text(w / 2, 128, text="CHOISISSEZ VOTRE CAMP", fill=UI["texte"],
                      font=(self.police, 12, "bold"))

        factions = self.factions_disponibles
        if not factions:
            c.create_text(w / 2, h / 2, text="Aucune faction disponible.",
                          fill=UI["muet"], font=(self.police, 12, "bold"))
            return

        cw, ch, esp = 292, 336, 24
        total = len(factions) * cw + (len(factions) - 1) * esp
        x0 = (w - total) / 2
        y0 = 170

        for i, camp in enumerate(factions):
            self._dessiner_carte_faction(c, camp, x0 + i * (cw + esp), y0, cw, ch)

        c.create_text(w / 2, y0 + ch + 34,
                      text="CLIQUEZ SUR UNE CARTE POUR LA DÉPLOYER",
                      fill=UI["muet"], font=(self.police, 9, "bold"))

    def _dessiner_carte_faction(self, c, camp, x, y, w, h) -> None:
        biome = _biome_depuis_nom(getattr(camp, "nom", ""))
        p = PALETTES_DA[biome]
        survole = camp is self._faction_survolee
        accent = p["ac2"] if survole else p["ac1"]

        self._blk(c, x + 4, y + 4, x + w + 4, y + h + 4, INK)
        if survole:
            self._blk(c, x - 4, y - 4, x + w + 4, y + h + 4, p["glow"])

        self._grad(c, x, y, x + w, y + h, p["mur"][0], p["mur"][2], pas=5)
        self._dither(c, x, y, x + w, y + h, p["mur"][2], p["mur"][1], 0.45)
        self._biseau(c, x, y, x + w, y + h, _eclair(p["mur"][0], 0.3), p["ink"], 2)
        c.create_rectangle(_sn(x), _sn(y), _sn(x + w), _sn(y + h),
                           outline=accent, width=3 if survole else 2)

        # bandeau de titre
        self._blk(c, x + 2, y + 2, x + w - 2, y + 34, p["ink"])
        c.create_text(_sn(x + w / 2), _sn(y + 18), text=(camp.nom or "?").upper(),
                      fill=p["glow"], font=(self.police, 12, "bold"))

        # portrait
        px0, py0, px1, py1 = x + 16, y + 46, x + w - 16, y + 194
        self._blk(c, px0, py0, px1, py1, p["ink"])
        self._dither(c, px0, py0, px1, py1, p["ink"], p["mur"][1], 0.6)
        c.create_rectangle(_sn(px0), _sn(py0), _sn(px1), _sn(py1),
                           outline=p["sd"], width=1)

        chef = camp.heros_disponibles[0] if camp.heros_disponibles else None
        sprite = _sprite_depuis_classe(chef)
        self._sprite(c, sprite, biome, (px0 + px1) / 2 - 21, py1 - 50, zoom=3)

        chef_nom = getattr(chef, "nom", None) or "Aucun chef"
        c.create_text(_sn(x + w / 2), _sn(py1 + 14), text=f"CHEF : {chef_nom}",
                      fill=p["ac2"], font=(self.police, 9, "bold"),
                      width=_sn(w - 32))

        bonus = (getattr(camp, "bonus_faction", "") or "—")
        c.create_text(_sn(x + w / 2), _sn(py1 + 52), text=bonus,
                      fill=UI["texte"], font=(self.police, 8),
                      width=_sn(w - 40), justify="center")

        # plaque de validation
        by = y + h - 44
        self._blk(c, x + 16, by, x + w - 16, by + 30, p["ink"])
        self._grad(c, x + 16, by, x + w - 16, by + 30,
                   _eclair(accent, 0.15) if survole else accent,
                   _assombri(accent, 0.35), pas=3)
        self._biseau(c, x + 16, by, x + w - 16, by + 30,
                     _eclair(accent, 0.45), _assombri(accent, 0.55), 2)
        c.create_text(_sn(x + w / 2), _sn(by + 15), text="DÉPLOYER",
                      fill=INK, font=(self.police, 10, "bold"))

        self._zones_factions.append((x, y, x + w, y + h, camp))

    def _faction_sous(self, x, y):
        for x0, y0, x1, y1, camp in reversed(self._zones_factions):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return camp
        return None

    def _survol_faction(self, e) -> None:
        camp = self._faction_sous(e.x, e.y)
        if camp is not self._faction_survolee:
            self._faction_survolee = camp
            self.canvas_menu.config(cursor="hand2" if camp else "")
            self._dessiner_ecran_faction()

    def _clic_faction(self, e) -> None:
        camp = self._faction_sous(e.x, e.y)
        if camp is not None:
            self._valider_faction(camp)

    # -- fond -------------------------------------------------------------

    def _choisir_fond(self) -> None:
        chemin = filedialog.askopenfilename(
            title="Choisir un fond de plateau",
            filetypes=[("Images / GIF", "*.gif *.png *.jpg *.jpeg *.bmp *.webp"),
                       ("Tous les fichiers", "*.*")],
        )
        if chemin:
            self.display.definir_fond(chemin)

    def definir_fond(self, chemin) -> None:
        self.display.definir_fond(chemin)

    # -- tour IA ----------------------------------------------------------

    def _annuler_job_ia(self) -> None:
        if self._job_ia is not None:
            try:
                self.root.after_cancel(self._job_ia)
            except tk.TclError:
                pass
            self._job_ia = None

    def _planifier_tour_ia(self) -> None:
        self._annuler_job_ia()
        if self.ecran_actuel != "partie":
            return
        if self.partie.etat_partie == "en_cours" and self.partie.joueur_actif.est_ia:
            self._job_ia = self.root.after(450, self._etape_ia)

    def _etape_ia(self) -> None:
        self._job_ia = None
        if self.ecran_actuel != "partie":
            return
        if self.partie.jouer_tour_ia_unique():
            self.display.rafraichir()
            self._planifier_tour_ia()

    # -- navigation -------------------------------------------------------

    def _valider_faction(self, camp) -> None:
        self._annuler_job_ia()
        if self.on_demarrer_faction:
            self.on_demarrer_faction(camp)
        self.afficher_ecran_partie()

    def afficher_ecran_faction(self) -> None:
        self._annuler_job_ia()
        self.ecran_actuel = "selection_faction"
        self.display.masquer_vue()
        self._faction_survolee = None
        self.frame_menu.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        self._planifier_menu()

    def afficher_ecran_partie(self) -> None:
        self._annuler_job_ia()
        self.ecran_actuel = "partie"
        self.frame_menu.pack_forget()
        self.display.partie = self.partie
        self.display.afficher_vue()
        self._planifier_tour_ia()

    def afficher_plateau(self) -> None:
        self.display.afficher_plateau()

    def afficher_actions(self) -> None:
        self.display.afficher_actions()

    # -- actions de jeu ---------------------------------------------------

    def _resoudre_ligne(self, carte, ligne_choisie=None):
        if carte is None:
            return None
        if ligne_choisie in ("corps_a_corps", "distance", "siege"):
            return ligne_choisie
        if carte.ligne == "polyvalent" or carte.type_carte == "cor":
            return self.display.demander_ligne(carte)
        return carte.ligne

    def _jouer_carte_depuis_ui(self, carte, ligne_choisie=None) -> None:
        if self.partie.joueur_actif != self.partie.joueur:
            return
        ligne = self._resoudre_ligne(carte, ligne_choisie=ligne_choisie)
        self.partie.executer_action("jouer_carte", carte, ligne_choisie=ligne)
        self.rafraichir()
        self._planifier_tour_ia()

    def action_selectionnee(self, action: str) -> None:
        if self.partie.joueur_actif != self.partie.joueur:
            return
        if action == "jouer_carte":
            carte = self.display.carte_selectionnee or (
                self.partie.joueur.main[0] if self.partie.joueur.main else None
            )
            ligne = self._resoudre_ligne(carte)
            self.partie.executer_action("jouer_carte", carte, ligne_choisie=ligne)
        elif action == "utiliser_chef":
            self.partie.executer_action("utiliser_chef")
        elif action == "passer":
            self.partie.executer_action("passer")
        self.rafraichir()
        self._planifier_tour_ia()

    def rafraichir(self) -> None:
        self.display.rafraichir()

    # -- cycle de vie -----------------------------------------------------

    def _fermer(self) -> None:
        self._annuler_job_ia()
        try:
            self.display.detruire()
        except Exception:
            pass
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()