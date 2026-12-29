# Valyo (eau) pour Home Assistant

[![Version](https://img.shields.io/github/v/release/tchangy-studio/valyo-ha?label=version)](https://github.com/tchangy-studio/valyo-ha/releases)
[![Licence MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)
[![HACS](https://img.shields.io/badge/HACS-officiel-41BDF5)](https://hacs.xyz)

Ta consommation d'eau **Valyo** dans Home Assistant : index du compteur, consommation de chaque jour, du mois,
et l'historique dans le **tableau de bord Énergie → Eau**.

Valyo est une filiale de Veolia avec son propre espace client (`valyo.monespace.eau.veolia.fr`). L'intégration Veolia
habituelle ne connaît que `eau.veolia.fr` : celle-ci ajoute le portail Valyo, avec tes identifiants de l'espace client.

## Ce que ça crée

Un appareil « Compteur d'eau Valyo <numéro du compteur> » avec :

| Capteur | Unité | Détail |
|---|---|---|
| Index compteur | m³ | dernier index relevé (attributs : date, fiabilité, numéro de compteur) |
| Consommation dernier jour relevé | L | attribut : les 7 derniers jours |
| Consommation du mois | m³ | somme des jours du mois en cours |
| Dernier relevé | date | jour du dernier relevé |

Et une statistique **`valyo:consommation_eau_<numéro du compteur>`** (une par compteur), une valeur par jour, à choisir dans
**Paramètres → Tableaux de bord → Énergie → Consommation d'eau**. Les 45 derniers jours sont importés dès l'installation.

> **Mise à jour depuis la 0.1.x** : la statistique a changé de nom. Dans **Paramètres → Tableaux de bord → Énergie**,
> retire l'ancienne (`valyo:consommation_eau`) et choisis la nouvelle.

Valyo publie les relevés avec un jour ou deux de décalage : l'intégration relit l'espace client toutes les 6 heures.

## Plusieurs compteurs

Un compteur par compte Valyo : ajoute l'intégration une fois par compte, chaque compteur a son appareil et sa statistique.
Si un même compte regroupe plusieurs compteurs, seul le premier est lu pour l'instant. C'est ton cas ?
[Ouvre un ticket](https://github.com/tchangy-studio/valyo-ha/issues) (sans tes informations personnelles), on regardera ensemble.

## Installation

**Marketplace / HACS** : cherche **Valyo**, installe **Valyo (eau)**, puis redémarre Home Assistant.

Si tu ne le trouves pas encore, ajoute ce dépôt comme dépôt personnalisé (`https://github.com/tchangy-studio/valyo-ha`,
catégorie « Intégration »).

**À la main** : copie `custom_components/valyo` dans le dossier `config/custom_components/` de Home Assistant, puis redémarre.

Ensuite : **Paramètres → Appareils et services → Ajouter une intégration → Valyo (eau)**, avec l'e-mail et le mot de
passe de ton espace client Valyo.

Si Valyo demande une vérification par SMS, connecte-toi une fois sur le site Valyo depuis le même réseau que
Home Assistant, puis réessaie. Si tu changes ton mot de passe Valyo, Home Assistant te le redemande tout seul.

## Sécurité et vie privée

- L'e-mail et le mot de passe restent dans Home Assistant ; ils ne servent qu'à lire ta consommation sur le site de Valyo.
- Aucune donnée n'est envoyée ailleurs que chez Valyo / Veolia.
- L'identifiant d'application Valyo écrit dans `const.py` est public (il est dans le code du site Valyo) : ce n'est pas un secret.

## Remerciements

L'accès au site repose sur la librairie [veolia-api](https://github.com/foXaCe/veolia-api) (licence MIT),
de [Jezza34000](https://github.com/Jezza34000/veolia-api), maintenue par [foXaCe](https://github.com/foXaCe) pour les
portails délégués de Veolia. Valyo n'est pas lié à ce projet : il s'agit d'une intégration non officielle.

## Qui est derrière ?

Tchangy Studio, c'est un papa de 4 enfants qui bricole sa maison connectée le soir, en binôme avec Claude.
Cette intégration est née pour la maison et partagée pour dépanner les autres abonnés Valyo.

Si elle te rend service : [un café sur Ko-fi](https://ko-fi.com/tchangystudio), à ton bon cœur.

## Licence

MIT — voir [LICENSE](LICENSE).

⭐ **Cette intégration vous est utile ?** Une étoile sur GitHub aide d'autres foyers à la trouver.
