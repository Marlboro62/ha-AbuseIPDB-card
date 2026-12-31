<p>
  ☕ <strong>Si cette intégration vous est utile, vous pouvez soutenir le projet :</strong>
</p>

<div style="white-space: nowrap; line-height: 0;">
  <a
    href="https://www.buymeacoffee.com/Marlboro62"
    target="_blank"
    rel="noopener noreferrer"
    style="display: inline-block; text-decoration: none; vertical-align: middle;"
  ><img
    src="https://img.buymeacoffee.com/button-api/?text=Offrir%20un%20caf%C3%A9&emoji=%E2%98%95&slug=Marlboro62&button_colour=FF5F5F&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00"
    alt="Offrir un café sur Buy Me a Coffee"
    height="45"
    style="display: block; border: 0;"
  ></a>&nbsp;&nbsp;<a
    href="https://ko-fi.com/M4M2QL45X"
    target="_blank"
    rel="noopener noreferrer"
    style="display: inline-block; text-decoration: none; vertical-align: middle;"
  ><img
    src="https://storage.ko-fi.com/cdn/kofi6.png?v=6"
    alt="Soutenir le projet sur Ko-fi"
    height="45"
    style="display: block; border: 0;"
  ></a>
</div>


# AbuseIPDB Radar

<img src="custom_components/abuseipdb_radar/brand/icon@2x.png" alt="Icône AbuseIPDB Radar" width="128">

[![Release](https://img.shields.io/github/v/release/Marlboro62/ha-AbuseIPDB-card)](https://github.com/Marlboro62/ha-AbuseIPDB-card/releases)
[![Marketplace Default](https://img.shields.io/badge/Marketplace-Default-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![Validation](https://github.com/Marlboro62/ha-AbuseIPDB-card/actions/workflows/validate.yml/badge.svg)](https://github.com/Marlboro62/ha-AbuseIPDB-card/actions/workflows/validate.yml)
[![Licence](https://img.shields.io/github/license/Marlboro62/ha-AbuseIPDB-card)](LICENSE)

> Projet indépendant, non affilié à AbuseIPDB.

Une adresse inconnue a tenté de se connecter à votre Home Assistant : **est-elle dangereuse ?** Cette intégration pose la question à [AbuseIPDB](https://www.abuseipdb.com/) et affiche la réponse sur une carte du monde.

- **Rien à installer sur un serveur** : une clé gratuite suffit
- **Échecs de connexion** à Home Assistant vérifiés automatiquement
- **Adresses bannies** par Home Assistant (`ip_bans.yaml`) vérifiées aussi
- **Carte Lovelace incluse**, avec un champ pour vérifier l'adresse de votre choix
- Adresses locales **jamais envoyées**, quota protégé

🎮 **[Essayer la démo en ligne](https://marlboro62.github.io/ha-AbuseIPDB-card/docs/demo.html)** : la vraie carte avec des données simulées, sans installer Home Assistant.

| Bleu nuit, liste affichée | Clair, liste masquée |
| --- | --- |
| ![Carte en bleu nuit](docs/carte.jpg) | ![Carte en clair](docs/carte-clair.jpg) |

*Aperçus avec des adresses réservées à la documentation et des valeurs fictives.*

## Installation

### 1. Créer une clé gratuite
Sur [abuseipdb.com](https://www.abuseipdb.com/account/api), créez un compte puis une clé API. Le compte gratuit permet **1 000 vérifications par jour**.

### 2. Installer l'intégration
Il faut **Home Assistant 2025.6 ou plus récent**.

**Avec le Marketplace** (appelé HACS avant Home Assistant 2026.11) : cherchez **AbuseIPDB Radar**, installez-la, puis redémarrez Home Assistant.

**À la main** : copiez `custom_components/abuseipdb_radar` dans `config/custom_components/`, puis redémarrez.

### 3. La configurer
**Paramètres → Appareils et services → Ajouter une intégration → AbuseIPDB Radar**, puis collez la clé. Elle est essayée une fois sur `1.1.1.1`.

Pour changer la clé ou le plafond quotidien ensuite : **⋮ → Reconfigurer**. Une clé laissée vide est conservée.

## Carte Lovelace

La carte est chargée automatiquement. Dans un tableau de bord : **Ajouter une carte → « AbuseIPDB Radar »**, ou en YAML :

```yaml
type: custom:abuseipdb-radar-card
entity: sensor.abuseipdb_radar_adresses
```

| Option | Défaut | Description |
|---|---|---|
| `entity` | `sensor.abuseipdb_radar_adresses` | Le capteur **Adresses** de l'intégration |
| `title` | `Réputation IP` | Titre de la carte |
| `theme` | `v2` | `v2` : style MyElectricalData (bleu nuit) ; `auto` : bleu nuit ou clair selon Home Assistant ; `ha` : thème Home Assistant |
| `font_size` | `100` | Taille de la police, de 70 à 150 % |
| `max` | `8` | Nombre d'adresses dans la liste |
| `show_map` | `true` | Carte du monde |
| `show_form` | `true` | Champ « Vérifier une adresse IP » |
| `show_cats` | `true` | Tuiles des verdicts, cliquables pour filtrer |
| `show_list` | `true` | Liste des adresses, avec son bouton **Afficher / Masquer** |
| `list_open` | `false` | Liste dépliée à l'ouverture |
| `show_footer` | `true` | Pied de carte |

Tout se règle aussi dans l'**éditeur visuel**. Exemple compact :

```yaml
type: custom:abuseipdb-radar-card
entity: sensor.abuseipdb_radar_adresses
theme: auto
show_map: false
max: 4
```

## Les verdicts

| Score AbuseIPDB | Verdict |
|---|---|
| 75 à 100 | 🔴 Malveillante |
| 25 à 74 | 🟠 Suspecte |
| 1 à 24 | 🟡 Signalée |
| 0 | 🟢 Non signalée, ce qui ne veut pas dire sûre |
| Aucun | ⚪ Non vérifiée : adresse locale, quota ou plafond atteint |

## Ce que l'intégration crée

| Entité | Rôle |
|---|---|
| `sensor.…_adresses` | Nombre d'adresses connues, sans les adresses elles-mêmes |
| `sensor.…_malveillantes` | Adresses malveillantes |
| `sensor.…_suspectes` | Adresses suspectes |
| `sensor.…_ip_bannies_par_ha` | Adresses présentes dans `ip_bans.yaml` |
| `sensor.…_quota_restant` | Vérifications restantes ; inconnu jusqu'à la première vérification |

### Action `abuseipdb_radar.check_ip`

```yaml
action: abuseipdb_radar.check_ip
data:
  ip: 8.8.8.8
  refresh: false   # true : redemande le verdict même s'il est récent
response_variable: avis
```

La réponse contient notamment `cat`, `score`, `pays`, `reseau` et `signalements`.

Action réservée aux **administrateurs** ; les automatisations peuvent l'utiliser.

## Vie privée et quota

- Les adresses vérifiées sont **envoyées à AbuseIPDB**. Les adresses locales ne le sont **jamais**.
- La liste des adresses n'est visible que des **administrateurs**. Les autres comptes voient seulement les nombres : ni carte du monde, ni liste, ni champ de vérification.
- La clé reste dans Home Assistant, jamais dans la carte.
- Un verdict est gardé **24 h**, ou **7 jours** pour une adresse bannie.
- Les vérifications automatiques sont plafonnées : **100 par jour** par défaut, `0` pour les désactiver.
- Une adresse est oubliée 7 jours après son dernier passage ; une adresse bannie reste tant qu'elle est dans `ip_bans.yaml`.
- Supprimer l'intégration efface les adresses mémorisées.

## Limites

- **Ce n'est pas une surveillance** : seules les adresses de ces sources sont vérifiées, et rien n'est bloqué. `ip_bans.yaml` n'est jamais modifié.
- AbuseIPDB donne le pays, pas la position : le point est près du centre du pays.
- Derrière un proxy, Home Assistant doit connaître la vraie adresse du visiteur (`use_x_forwarded_for` et `trusted_proxies`).
- La carte reçoit au plus 80 adresses ; 300 sont mémorisées.

Pour surveiller les journaux d'un serveur web, voir [CrowdSec Radar](https://github.com/Marlboro62/ha-crowdsec-card). Les deux se complètent : CrowdSec Radar peut demander l'avis d'AbuseIPDB en un clic.

## Développement

```bash
python tests/test_reputation.py
pip install pytest-homeassistant-custom-component
python -m pytest tests/test_integration.py -o asyncio_mode=auto
```

## Licence

[AGPL-3.0](LICENSE) © 2026 Marlboro62. Données : [AbuseIPDB](https://www.abuseipdb.com/).
