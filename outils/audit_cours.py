#!/usr/bin/env python3
"""Audit d'un chapitre : cours MathsIORI + présentation COURSPRESENTATION.

Usage :
    python3 outils/audit_cours.py "<chemin cours.html>" "<chemin presentation.html>"
    (la présentation est facultative)

Vérifie automatiquement les règles du CLAUDE.md qui se contrôlent par programme.
À lancer après TOUTE modification d'un cours ou d'une présentation, avant de livrer.
Ne remplace pas la relecture visuelle (captures de chaque slide, toutes étapes affichées).
"""
import os
import re
import sys

from bs4 import BeautifulSoup

BOITES = ['definition', 'example', 'important', 'remarque', 'method', 'calcul-detail', 'property', 'exercice']
problemes = []


def signaler(fichier, msg, extrait=''):
    extrait = re.sub(r'\s+', ' ', extrait).strip()[:90]
    problemes.append(f"[{os.path.basename(fichier)}] {msg}" + (f"  →  « {extrait} »" if extrait else ''))


def texte(el):
    return el.get_text(' ', strip=True)


def fraction_en_ligne(fichier, soup):
    """Fractions écrites a/b dans le texte (hors formules de tableur / code)."""
    for node in soup.find_all(string=re.compile(r'\b\d+\s*/\s*\d+\b')):
        parent = node.parent
        if parent.name in ('script', 'style', 'code', 'strong', 'b'):
            continue
        if node.strip().startswith('=') or '=' + node.strip().split('/')[0] in node:
            continue
        signaler(fichier, "Fraction écrite en ligne (utiliser .frac)", node)


def images(fichier, soup):
    base = os.path.dirname(fichier)
    for img in soup.find_all('img'):
        src = img.get('src', '')
        if src and not src.startswith('http') and not os.path.exists(os.path.join(base, src)):
            signaler(fichier, "Image introuvable", src)


def boites_imbriquees(fichier, soup):
    for b in BOITES:
        for el in soup.select('.' + b):
            parent = el.find_parent(class_=BOITES)
            if parent is not None:
                signaler(fichier, f"Cadre .{b} dans un autre cadre .{parent['class'][0]} (règle 7)", texte(el))


def typo(fichier, soup):
    corps = texte(soup.body or soup)
    for motif, msg in [(r'\bème\b|<sup>ème', "« ème » : écrire e en exposant"),
                       (r'évènement', "« évènement » : harmoniser en « événement »"),
                       (r'\d%', "Espace manquante avant %"),
                       (r'\d° ?C\b', "Écrire 25 °C"),
                       (r'\s[;:!?]\S', "Espace après ponctuation double")]:
        for m in re.finditer(motif, corps):
            signaler(fichier, msg, corps[max(0, m.start() - 30):m.end() + 30])
    if re.search(r'<sup>ème</sup>', str(soup)):
        signaler(fichier, "« ème » en exposant : écrire <sup>e</sup>")


def audit_cours(fichier):
    soup = BeautifulSoup(open(fichier, encoding='utf-8').read(), 'html.parser')
    for h in soup.find_all(['h2', 'h3']):
        if re.match(r'^\s*([IVX]+\.|\d+\)|[a-z]\))', texte(h)):
            signaler(fichier, f"Préfixe en dur dans un {h.name} (numérotation automatique en CSS)", texte(h))
    if not soup.find('script', src=re.compile(r'impression\.js')):
        signaler(fichier, "impression.js absent (bouton Imprimer)")
    if soup.find('iframe', src=re.compile('animations/')) and not soup.find('script', src=re.compile('iframe-autoresize')):
        signaler(fichier, "Iframe d'animation sans iframe-autoresize.js")
    for el in soup.select('.highlight, [style*="background-color: yellow"]'):
        signaler(fichier, "Surlignage jaune : utiliser le soulignement rouge", texte(el))
    fraction_en_ligne(fichier, soup)
    images(fichier, soup)
    boites_imbriquees(fichier, soup)
    typo(fichier, soup)
    return soup


def audit_presentation(fichier, soup_cours=None):
    html = open(fichier, encoding='utf-8').read()
    soup = BeautifulSoup(html, 'html.parser')
    slides = soup.select('div.content > div.slide')
    # Une slide par titre (règle n°2) : chaque h2 / h3 démarre une slide, sauf le premier
    # sous-titre qui suit immédiatement son h2 sans contenu intercalaire (il partage la slide).
    if soup_cours is not None:
        titres = soup_cours.find_all(['h2', 'h3'])
        partages = sum(1 for t in titres if t.name == 'h3'
                       and (t.find_previous_sibling() is not None and t.find_previous_sibling().name == 'h2'))
        attendu = 1 + len(titres) - partages
        if len(slides) != attendu:
            signaler(fichier, f"{len(slides)} slides au lieu de {attendu} (titre + une slide par titre h2/h3 du cours, règle n°2)")
    for i, sl in enumerate(slides[1:], start=2):
        h2 = sl.find('h2')
        if h2 is None and sl.find('h3') is None:
            signaler(fichier, f"Slide {i} sans titre h2/h3 (slide de « suite » ou « fin » ?)", texte(sl))
        elif h2 is not None and not re.match(r'^\s*[IVX]+\.', texte(h2)):
            signaler(fichier, f"Slide {i} : numéro romain absent du h2", texte(h2))
    # slideTitles
    js = os.path.join(os.path.dirname(fichier), (soup.find('script', src=re.compile(r'^script-')) or {}).get('src', ''))
    if os.path.isfile(js):
        m = re.search(r'slideTitles\s*=\s*\[(.*?)\];', open(js, encoding='utf-8').read(), re.S)
        if m:
            n = len(re.findall(r'"[^"]*"', m.group(1)))
            if n != len(slides):
                signaler(js, f"slideTitles contient {n} titres pour {len(slides)} slides")
    # Étapes
    for st in soup.select('.step'):
        if 'enonce' in st.get('class', []):
            continue
        if st.find(['ul', 'ol']):
            signaler(fichier, "Liste à puces dans une seule étape (une étape par puce, règle 3)", texte(st))
        if st.find('br') and st.name != 'tr':
            signaler(fichier, "<br> dans une étape : deux phrases = deux étapes (règle 3)", texte(st))
        t = texte(st)
        if len(re.findall(r'(?<![<>!=])\s=\s', t)) >= 2 and not st.find(class_='step-inline'):
            signaler(fichier, "Plusieurs égalités sur une même ligne (une égalité par étape)", t)
        if len(re.findall(r'[.!?]\s+[A-ZÉÈÀ]', t)) >= 1 and not st.find(['table', 'img']):
            signaler(fichier, "Plusieurs phrases dans une étape ? (vérifier)", t)
    for el in soup.select('[class]'):
        for c in el['class']:
            if c in BOITES:
                break
    styles = os.path.join(os.path.dirname(fichier), '../../styles.css')
    if os.path.isfile(styles):
        css = open(styles, encoding='utf-8').read() + ''.join(s.get_text() for s in soup.find_all('style'))
        for el in soup.select('div.content [class]'):
            for c in el['class']:
                if c in ('slide', 'active', 'step', 'visible', 'step-inline', 'enonce', 'fq', 'fq-trigger', 'ul-trigger', 'ul-reveal', 'section-title', 'frac', 'num', 'den', 'fracbar'):
                    continue
                if not re.search(r'\.' + re.escape(c) + r'\b', css):
                    signaler(fichier, f"Classe .{c} non définie dans styles.css", texte(el))
    fraction_en_ligne(fichier, soup)
    images(fichier, soup)
    boites_imbriquees(fichier, soup)
    typo(fichier, soup)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sc = audit_cours(sys.argv[1])
    if len(sys.argv) > 2:
        audit_presentation(sys.argv[2], sc)
    vus = []
    for p in problemes:
        if p not in vus:
            vus.append(p)
    if vus:
        print(f"{len(vus)} point(s) à vérifier :")
        for p in vus:
            print(' -', p)
        sys.exit(2)
    print("Aucun problème détecté par l'audit automatique (faire aussi la relecture visuelle).")
