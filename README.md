# AbuseIPDB Radar

<img src="custom_components/abuseipdb_radar/brand/icon@2x.png" alt="Icône AbuseIPDB Radar" width="128">

[![Release](https://img.shields.io/github/v/release/Marlboro62/ha-AbuseIPDB-card?include_prereleases)](https://github.com/Marlboro62/ha-AbuseIPDB-card/releases)
[![Validation](https://github.com/Marlboro62/ha-AbuseIPDB-card/actions/workflows/validate.yml/badge.svg)](https://github.com/Marlboro62/ha-AbuseIPDB-card/actions/workflows/validate.yml)

> **Version bêta.** Projet indépendant, non affilié à AbuseIPDB.

Intégration et carte Home Assistant : la réputation des adresses IP d'après [AbuseIPDB](https://www.abuseipdb.com/), sur une carte du monde. Rien à installer sur un serveur, il suffit d'une clé gratuite.

![Carte AbuseIPDB Radar, données fictives](docs/carte.jpg)

## D'où viennent les adresses

- **Échecs de connexion à Home Assistant**, repérés automatiquement
- **Bannissements de Home Assistant** (`ip_bans.yaml`), lus au démarrage puis toutes les heures, sans jamais modifier le fichier
- **Saisie manuelle** dans la carte
- **Vos automatisations**, avec l'action `abuseipdb_radar.check_ip`

## Installation

1. Créer une clé gratuite sur [AbuseIPDB](https://www.abuseipdb.com/account/api).
2. Marketplace (HACS) → Dépôts personnalisés → `https://github.com/Marlboro62/ha-AbuseIPDB-card`, catégorie **Intégration**. Activer les versions bêta, installer, redémarrer.
3. Paramètres → Appareils et services → Ajouter → **AbuseIPDB Radar**, puis saisir la clé.
4. Ajouter la carte :

```yaml
type: custom:abuseipdb-radar-card
entity: sensor.abuseipdb_radar_adresses
title: Réputation IP   # facultatif
max: 8                 # adresses listées, facultatif
```

Pour changer la clé ou le plafond : AbuseIPDB Radar → ⋮ → Reconfigurer.

## Verdicts

| Score AbuseIPDB | Verdict |
|---|---|
| 75 à 100 | Malveillante |
| 25 à 74 | Suspecte |
| 1 à 24 | Signalée |
| 0 | Non signalée, ce qui ne veut pas dire sûre |
| Aucun | Non vérifiée (quota ou plafond atteint) |

## Vie privée et quota

- Les adresses vérifiées sont **envoyées à AbuseIPDB**. Les adresses privées ou locales ne le sont jamais.
- La clé reste dans Home Assistant, jamais dans la carte.
- À l'ajout de l'intégration, la clé est essayée sur `1.1.1.1`.
- Un verdict est gardé 24 h avant d'être redemandé, une adresse 7 jours après son dernier passage. Une adresse bannie reste tant qu'elle est dans `ip_bans.yaml`, son verdict est gardé 7 jours.
- Les vérifications automatiques sont plafonnées par jour (100 par défaut ; le compte gratuit en permet 1000).
- Supprimer l'intégration efface les adresses mémorisées.

## Limites

- Ce n'est pas une surveillance : seules les adresses fournies par ces sources sont vérifiées. Rien n'est bloqué.
- AbuseIPDB donne le pays, pas la position : le point est près du centre du pays.
- Derrière un proxy, Home Assistant doit connaître la vraie adresse du visiteur (`use_x_forwarded_for` et `trusted_proxies`).

Pour une vraie surveillance des journaux, voir [CrowdSec Radar](https://github.com/Marlboro62/ha-crowdsec-card).

## Soutenir le projet

[Buy Me a Coffee](https://www.buymeacoffee.com/Marlboro62) · [Ko-fi](https://ko-fi.com/M4M2QL45X)

Licence MIT.
