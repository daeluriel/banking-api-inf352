# SPÉCIFICATIONS DU SYSTÈME DE GESTION DES TRANSACTIONS BANCAIRES
## INF352 — Software Testing | Université de Yaoundé

---

## TABLE DES MATIÈRES

1. [Présentation du système](#1-présentation)
2. [Spécifications fonctionnelles](#2-spécifications-fonctionnelles)
3. [Spécifications non-fonctionnelles](#3-spécifications-non-fonctionnelles)
4. [Interface Administrateur](#4-interface-administrateur)
5. [Licence Utilisateur](#5-licence-utilisateur)
6. [Glossaire](#6-glossaire)

---

## 1. PRÉSENTATION DU SYSTÈME

### 1.1 Contexte

Le Système de Gestion des Transactions Bancaires (SGTB) est une application backend construite avec **FastAPI (Python)** et une base de données **SQLite/PostgreSQL**. Il expose une API RESTful documentée via **Swagger UI** et permet la gestion complète des comptes bancaires et des transactions financières.

### 1.2 Parties prenantes

| Partie Prenante | Rôle |
|----------------|------|
| Administrateur | Gestion globale du système |
| Agent Bancaire | Opérations de guichet |
| Client | Consultation et transactions personnelles |
| Développeur | Intégration via API |

---

## 2. SPÉCIFICATIONS FONCTIONNELLES

### 2.1 Gestion des Utilisateurs

#### SF-U01 — Création d'un utilisateur

**Description :** Le système doit permettre l'ajout d'un nouvel utilisateur.

**Préconditions :** L'administrateur ou l'agent est authentifié.

**Données requises :**
- Prénom et nom (2–100 caractères)
- Adresse email (unique, format valide)
- Numéro de téléphone (unique, format E.164)
- Mot de passe (min. 8 caractères, 1 majuscule, 1 chiffre)
- Rôle : `client`, `agent`, `admin`
- Dépôt initial (optionnel, ≥ 0 XAF)

**Post-conditions :**
- Un numéro de compte unique est généré automatiquement (format `BNK-YYYYXXXXXX`).
- Le compte est actif par défaut.
- Un email de confirmation est envoyé.

**Exceptions :**
- Email déjà utilisé → erreur 400
- Téléphone déjà utilisé → erreur 400
- Données invalides → erreur 422

---

#### SF-U02 — Liste des utilisateurs

**Description :** Le système doit permettre de consulter la liste paginée des utilisateurs.

**Préconditions :** L'utilisateur est authentifié.

**Paramètres disponibles :**
- `page`, `per_page` : pagination
- `role` : filtre par rôle
- `status` : filtre par statut (`active`, `suspended`, `closed`)
- `search` : recherche par nom, email ou numéro de compte

**Post-conditions :** Retourne une liste paginée avec le total.

---

#### SF-U03 — Consultation d'un utilisateur

**Description :** Obtenir les détails d'un utilisateur par son identifiant.

**Préconditions :** L'utilisateur est authentifié.

**Post-conditions :** Retourne le profil complet (sans le mot de passe).

---

#### SF-U04 — Mise à jour d'un utilisateur

**Description :** Modifier les informations d'un utilisateur.

**Préconditions :** L'administrateur est authentifié.

**Champs modifiables :** Prénom, Nom, Téléphone, Statut du compte.

**Contraintes :** Seul l'administrateur peut modifier le statut.

---

#### SF-U05 — Désactivation d'un utilisateur

**Description :** Désactiver un compte (suppression logique).

**Préconditions :** L'administrateur est authentifié.

**Post-conditions :** Le compte est marqué `is_active = false` et `status = closed`. L'historique des transactions est conservé.

---

### 2.2 Authentification

#### SF-A01 — Connexion

**Description :** Authentifier un utilisateur et lui délivrer un token JWT.

**Données requises :** Email + Mot de passe.

**Post-conditions :** Retourne un `access_token` JWT valide 1 heure.

**Exceptions :**
- Identifiants incorrects → erreur 401
- Compte désactivé → erreur 403

---

### 2.3 Gestion des Transactions

#### SF-T01 — Dépôt

**Description :** Ajouter des fonds sur un compte bancaire.

**Préconditions :** Authentifié (admin/agent). Compte destinataire actif.

**Règles métier :**
- Montant > 0
- Compte actif uniquement
- Générer une référence unique (format `TXN-YYYYMMDDHHMMSS-XXXX`)

**Post-conditions :** Solde mis à jour. Transaction enregistrée avec statut `completed`.

---

#### SF-T02 — Retrait

**Description :** Retirer des fonds de son propre compte.

**Préconditions :** Authentifié. Compte actif.

**Règles métier :**
- Montant > 0
- Solde suffisant (solde ≥ montant)

**Exceptions :**
- Solde insuffisant → erreur 400 avec solde actuel affiché

---

#### SF-T03 — Virement

**Description :** Transférer des fonds vers un autre compte.

**Préconditions :** Authentifié. Les deux comptes sont actifs.

**Règles métier :**
- Montant > 0
- Compte expéditeur ≠ compte destinataire
- Solde expéditeur suffisant
- Atomicité : débit et crédit simultanés

---

#### SF-T04 — Historique des transactions

**Description :** Consulter l'historique paginé des transactions.

**Accès :**
- Client : voit uniquement ses propres transactions
- Admin : voit toutes les transactions du système

**Filtres :** Type (dépôt, retrait, virement), statut, date.

---

## 3. SPÉCIFICATIONS NON-FONCTIONNELLES

### 3.1 Performance

| ID | Exigence | Cible |
|----|----------|-------|
| SNF-P01 | Temps de réponse moyen des API | ≤ 200 ms |
| SNF-P02 | Temps de réponse sous charge (100 utilisateurs simultanés) | ≤ 500 ms |
| SNF-P03 | Débit maximal supporté | ≥ 500 requêtes/seconde |
| SNF-P04 | Disponibilité du système | ≥ 99.5% (SLA mensuel) |

### 3.2 Sécurité

| ID | Exigence |
|----|----------|
| SNF-S01 | Authentification par JWT (HS256), expiration 1h |
| SNF-S02 | Mots de passe hashés avec bcrypt (cost factor ≥ 12) |
| SNF-S03 | Toutes les communications chiffrées via HTTPS/TLS 1.2+ |
| SNF-S04 | Rate limiting : max 100 requêtes/min par IP |
| SNF-S05 | Protection contre les injections SQL (ORM obligatoire) |
| SNF-S06 | Journalisation de toutes les opérations sensibles (audit log) |
| SNF-S07 | Les mots de passe et tokens ne sont jamais retournés dans les réponses |
| SNF-S08 | Validation et sanitisation de toutes les entrées utilisateur |

### 3.3 Fiabilité

| ID | Exigence |
|----|----------|
| SNF-F01 | Les transactions sont atomiques (ACID) |
| SNF-F02 | Sauvegarde automatique de la base de données toutes les 24h |
| SNF-F03 | Journaux d'erreurs conservés 90 jours minimum |
| SNF-F04 | Mécanisme de reprise automatique après panne (retry) |

### 3.4 Maintenabilité

| ID | Exigence |
|----|----------|
| SNF-M01 | Code couvert à ≥ 80% par des tests unitaires |
| SNF-M02 | Documentation API à jour via Swagger (OpenAPI 3.0) |
| SNF-M03 | Versionnement des API (préfixe `/api/v1/`) |
| SNF-M04 | Architecture modulaire (MVC séparant modèles, schémas, routes) |

### 3.5 Portabilité

| ID | Exigence |
|----|----------|
| SNF-PT01 | Compatible Python ≥ 3.9 |
| SNF-PT02 | Déployable sur Linux (Ubuntu 20.04+), Docker |
| SNF-PT03 | Base de données interchangeable via ORM (SQLite ↔ PostgreSQL) |

### 3.6 Conformité

| ID | Exigence |
|----|----------|
| SNF-C01 | Respect des normes COBAC (réglementation bancaire CEMAC) |
| SNF-C02 | Conformité RGPD pour les données personnelles |
| SNF-C03 | Transactions en XAF (Franc CFA) par défaut |

---

## 4. INTERFACE ADMINISTRATEUR

### 4.1 Spécifications Fonctionnelles de l'Interface Admin

#### 4.1.1 Tableau de bord (Dashboard)

- Affichage du nombre total d'utilisateurs actifs, suspendus, fermés
- Nombre de transactions du jour (dépôts, retraits, virements)
- Volume total des transactions du jour en XAF
- Alertes : transactions en attente, comptes suspects

#### 4.1.2 Gestion des Utilisateurs (Admin)

| Fonctionnalité | Description |
|----------------|-------------|
| Créer un utilisateur | Formulaire complet avec rôle et dépôt initial |
| Lister tous les utilisateurs | Vue paginée avec filtres et recherche |
| Voir le profil complet | Détails + historique des transactions |
| Modifier le statut | Activer / Suspendre / Fermer un compte |
| Réinitialiser le mot de passe | Envoi d'un lien de réinitialisation |
| Désactiver un compte | Suppression logique avec conservation des données |

#### 4.1.3 Supervision des Transactions

| Fonctionnalité | Description |
|----------------|-------------|
| Voir toutes les transactions | Historique global paginé avec filtres |
| Filtrer par type | Dépôt, retrait, virement |
| Filtrer par date | Plage de dates personnalisable |
| Exporter les transactions | Export CSV ou PDF |
| Annuler une transaction | (Statut `pending` uniquement) |

#### 4.1.4 Gestion des Rôles et Permissions

| Rôle | Dépôt | Retrait | Virement | Gestion utilisateurs | Supervision |
|------|-------|---------|----------|----------------------|-------------|
| Admin | ✅ | ✅ | ✅ | ✅ | ✅ |
| Agent | ✅ | ✅ | ✅ | ❌ | ❌ |
| Client | ❌ | ✅ (propre) | ✅ (propre) | ❌ | ❌ |

#### 4.1.5 Journaux d'Audit

- Chaque action administrative est enregistrée (qui, quoi, quand, depuis quelle IP)
- Filtrage par type d'action, utilisateur, date
- Export des journaux au format CSV

### 4.2 Spécifications Non-Fonctionnelles de l'Interface Admin

| ID | Exigence |
|----|----------|
| SNFA-01 | Accès strictement réservé aux comptes de rôle `admin` |
| SNFA-02 | Session administrative expire après 30 minutes d'inactivité |
| SNFA-03 | Double authentification (2FA) recommandée pour les admins |
| SNFA-04 | Toutes les actions admin sont journalisées dans un audit log immuable |
| SNFA-05 | Interface accessible uniquement depuis des IP autorisées (whitelist) |
| SNFA-06 | Temps de chargement du tableau de bord ≤ 3 secondes |

---

## 5. LICENCE UTILISATEUR

### 5.1 Objet de la Licence

Cette licence régit l'utilisation du Système de Gestion des Transactions Bancaires (SGTB) développé dans le cadre du cours **INF352 — Software Testing**.

### 5.2 Droits Accordés

#### 5.2.1 Licence Académique (Gratuite)

Accordée aux étudiants et enseignants de l'université.

**Droits :**
- Utilisation à des fins d'apprentissage et de recherche
- Modification du code source pour les travaux académiques
- Déploiement sur environnement de test local uniquement

**Restrictions :**
- Aucune utilisation commerciale
- Redistribution interdite sans autorisation
- Utilisation de données réelles de clients interdite

#### 5.2.2 Licence Commerciale

Accordée aux institutions financières et entreprises.

**Droits :**
- Déploiement en production
- Modification et intégration dans des systèmes existants
- Support technique prioritaire

**Obligations :**
- Paiement des frais de licence annuels
- Respect des normes COBAC et réglementations CEMAC
- Audit de sécurité annuel obligatoire

### 5.3 Conditions Générales d'Utilisation

#### 5.3.1 Obligations de l'Utilisateur

1. **Confidentialité** : L'utilisateur s'engage à ne pas divulguer ses identifiants de connexion.
2. **Usage légal** : L'utilisation à des fins frauduleuses, de blanchiment ou de financement illicite est strictement interdite.
3. **Signalement** : Toute anomalie ou vulnérabilité détectée doit être immédiatement signalée à l'administrateur.
4. **Responsabilité** : L'utilisateur est responsable de toutes les transactions effectuées depuis son compte.

#### 5.3.2 Responsabilités du Fournisseur

1. **Disponibilité** : Garantie de disponibilité de 99.5% mensuel (hors maintenance planifiée).
2. **Sécurité** : Protection des données conformément au RGPD et aux normes bancaires.
3. **Sauvegarde** : Sauvegarde quotidienne des données avec conservation 30 jours.
4. **Support** : Assistance technique disponible en heures ouvrables (8h–18h, Lun–Ven).

#### 5.3.3 Résiliation

La licence peut être résiliée dans les cas suivants :
- Non-paiement des frais de licence (licence commerciale)
- Violation des conditions d'utilisation
- Utilisation frauduleuse détectée
- Demande de l'utilisateur (avec préavis de 30 jours)

### 5.4 Propriété Intellectuelle

Le code source, la documentation et les algorithmes du SGTB sont la propriété intellectuelle de l'équipe de développement INF352. Toute reproduction partielle ou totale sans autorisation écrite est interdite.

### 5.5 Limitations de Responsabilité

Le fournisseur ne saurait être tenu responsable :
- Des pertes financières dues à une utilisation incorrecte du système par l'utilisateur
- Des interruptions de service causées par des facteurs externes (coupures réseau, force majeure)
- Des dommages indirects résultant de l'utilisation du système

---

## 6. GLOSSAIRE

| Terme | Définition |
|-------|-----------|
| API | Application Programming Interface — Interface de programmation exposée via HTTP |
| JWT | JSON Web Token — Token d'authentification signé et encodé |
| XAF | Franc CFA d'Afrique Centrale — Monnaie officielle de la zone CEMAC |
| COBAC | Commission Bancaire de l'Afrique Centrale |
| CEMAC | Communauté Économique et Monétaire de l'Afrique Centrale |
| RGPD | Règlement Général sur la Protection des Données |
| SLA | Service Level Agreement — Accord de niveau de service |
| ORM | Object-Relational Mapper — SQLAlchemy dans ce système |
| bcrypt | Algorithme de hashage des mots de passe |
| ACID | Atomicité, Cohérence, Isolation, Durabilité (propriétés des transactions BD) |
| Swagger | Interface web de documentation et test des APIs (OpenAPI) |
| Rate Limiting | Limitation du nombre de requêtes par unité de temps |

---

*Document rédigé pour le cours INF352 — Software Testing*
*Université de Yaoundé | Année académique 2024–2025*
