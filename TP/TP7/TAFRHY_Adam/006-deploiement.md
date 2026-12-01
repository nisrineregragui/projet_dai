# ADR 006 : déploiement de MaintAI par image Docker

Date : 01/12/2026 · Auteurs : Adam TAFRHY

## Contexte

La machine de déploiement ne doit pas avoir besoin de Python ni du code source pour exécuter MaintAI. Le déploiement doit pourtant utiliser une image reproductible, un modèle entraîné dans la CI et un moyen fiable de revenir à une version antérieure.

## Options étudiées

1. Construire l'image directement sur la machine de déploiement : simple pour un seul PC, mais dépendante du code source, lente à déployer et peu reproductible.
2. Publier une image Docker versionnée dans GHCR : le runtime est contenu dans une image, tandis que le modèle et les données restent des artefacts déployés séparément.

## Décision

Nous retenons la publication des images GHCR taguées `v*` avec Docker Compose sur la machine de déploiement. La variable `MAINTAI_IMAGE` identifie explicitement la version, et `docker compose up -d` recrée les conteneurs sans compilation locale.

## Conséquences

Cette décision facilite les mises à jour atomiques, les retours arrière et le partage de l'exécution sur plusieurs machines. Elle impose néanmoins de conserver séparément le modèle et les données, de gérer `MAINTAI_IMAGE` dans un `.env` non versionné et de vérifier que les artefacts produits par la CI correspondent à l'image déployée.
