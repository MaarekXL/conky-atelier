# D’où viennent les mesures

Atelier lit les fichiers et les bibliothèques que Linux et les pilotes fournissent. Il n’installe aucun pilote et ne demande aucun mot de passe. Cette page donne la source de chaque mesure, par fabricant, pour vérifier une valeur ou comprendre pourquoi elle manque.

Dans la liste des mesures, chaque ligne nomme le fabricant, puis le pilote quand il y a plusieurs cartes : « Intel · i915 », « AMD · amdgpu », « NVIDIA · nvidia ».

## Carte graphique

| Mesure | AMD (`amdgpu`) | Intel (`i915`, `xe`) | NVIDIA (`nvidia`) |
|---|---|---|---|
| Charge du GPU | `gpu_busy_percent` | Travail des programmes, dans `/proc/*/fdinfo` | `nvmlDeviceGetUtilizationRates` |
| GPU en éveil | — | `rc6_residency_ms` ou `idle_residency_ms` | — |
| Température du GPU | `temp1_input` | `temp1_input` avec i915, `temp2_input` avec xe, sur une carte séparée | `nvmlDeviceGetTemperature` |
| Mémoire du GPU utilisée | `mem_info_vram_used` | — | `nvmlDeviceGetMemoryInfo` |
| Fréquence du GPU | `freq1_input` | `rps_act_freq_mhz` ou `act_freq` | `nvmlDeviceGetClockInfo` |
| Puissance du GPU | `power1_average` ou `power1_input` | Calculée d’après `energy1_input`, sur une carte séparée | `nvmlDeviceGetPowerUsage` |
| Ventilateur du GPU (1.12.1) | `fan1_input` | `fan1_input`, sur une carte séparée | `nvmlDeviceGetFanSpeedRPM` |

- **Charge d’une carte Intel** (1.12.1). Intel ne donne aucun chiffre pour toute la carte. Ses pilotes comptent le travail de chaque programme, et Linux ne vous montre que les vôtres. Atelier les additionne et retient le moteur le plus occupé. Un programme d’un autre utilisateur n’est donc pas compté. Le temps d’éveil couvre toute la carte, mais une carte en éveil n’est pas toujours occupée.
- **Puce graphique du processeur.** Elle n’a ni ventilateur ni température à elle : suivez la température du processeur. Chez AMD, sa puissance comprend le processeur.
- **Carte en veille.** Sur un portable à deux cartes, lire une sonde pourrait réveiller la seconde et vider la batterie. Tant qu’elle dort, ses mesures sont indisponibles.
- **NVIDIA.** Les mesures demandent le pilote NVIDIA et sa bibliothèque `libnvidia-ml.so.1`. Chaque carte a sa ligne depuis la 1.12.1. Le pilote libre `nouveau` donne la température et le ventilateur de certaines cartes, mais ni la charge ni la mémoire.

## Processeur

| Mesure | Source |
|---|---|
| Charge, fréquence, charge moyenne | `/proc/stat`, `cpufreq`, `/proc/loadavg` |
| Température, Intel | `coretemp`, la sonde « Package id » |
| Température, AMD | `k10temp`, d’abord `Tdie`, sinon `Tctl` |
| Puissance du processeur (1.12.1) | Calculée d’après `energy_uj`, dans `/sys/class/powercap` |

Certains processeurs AMD décalent `Tctl` vers le haut pour piloter les ventilateurs. Atelier préfère donc `Tdie`, la température de la puce, quand elle existe.

**Puissance du processeur** est indisponible sur la plupart des ordinateurs : Linux réserve ce compteur à l’administrateur, car il pourrait aider un programme à deviner des secrets. Atelier ne change pas cette protection.

## Autres sondes

**Sonde de température**, **Vitesse du ventilateur** et **Tension** listent tout ce que contient `/sys/class/hwmon`. Atelier traduit les pilotes courants : `nvme` devient « SSD », `iwlwifi` « Wi-Fi », `acpitz` « Carte mère ». Un pilote inconnu garde son nom. Un ordinateur de bureau demande parfois `lm-sensors` et sa commande `sensors-detect` pour montrer les ventilateurs de sa carte mère.

## Adresses

| Mesure | Source | Passe par Internet |
|---|---|---|
| Adresse IP privée | L’interface réseau utilisée | Non |
| Adresse IP publique (1.12.1) | `api.ipify.org` | Oui, après votre accord |

L’adresse privée est celle de votre ordinateur sur votre réseau local. L’adresse publique est celle de votre connexion, vue par les sites web. Avec un VPN, c’est celle du VPN.

Pour connaître l’adresse publique, il faut interroger un ordinateur hors de votre réseau. Atelier vous demande donc votre accord avant la première demande. Vous pouvez changer d’avis dans **Réglages**, avec **Demander l’adresse IP publique**. Une scène reçue de quelqu’un d’autre ne peut pas en décider pour vous. L’adresse n’est jamais écrite dans un projet, mais elle se lit sur une capture de votre bureau.

## Ce qui a été essayé

Les mesures ont été essayées pour de vrai sur un processeur Intel et sa puce graphique `i915`. Les cartes AMD, les cartes Intel séparées et les cartes NVIDIA ont été vérifiées avec des fichiers et une bibliothèque simulés, d’après la documentation du noyau et de NVIDIA. Si une valeur vous paraît fausse sur la vôtre, signalez-le avec le nom de la carte et de son pilote.

## Références

- Linux : [amdgpu, charge et mémoire](https://docs.kernel.org/gpu/amdgpu/driver-misc.html), [amdgpu, sondes](https://docs.kernel.org/gpu/amdgpu/thermal.html), [i915](https://kernel.org/doc/Documentation/ABI/testing/sysfs-driver-intel-i915-hwmon), [xe](https://kernel.org/doc/Documentation/ABI/testing/sysfs-driver-intel-xe-hwmon), [utilisation par programme](https://docs.kernel.org/gpu/drm-usage-stats.html), [coretemp](https://www.kernel.org/doc/Documentation/hwmon/coretemp.rst), [k10temp](https://www.kernel.org/doc/Documentation/hwmon/k10temp.rst)
- NVIDIA : [NVML, lectures](https://docs.nvidia.com/deploy/nvml-api/api/group__nvmlDeviceQueries.html)
