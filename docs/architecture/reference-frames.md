# Referenciais, navegação e unidades

Convenções verificadas nas definições Python kRPC 0.8.0 e no KSP local. Usar unidades SI e radianos, UT em segundos para dinâmica e UTC para auditoria. CSV legado mantém latitudes, longitudes e ângulos publicados em graus. Não combinar vetores sem origem, eixos e época compatíveis.

| Referencial | Origem e eixos X, Y, Z |
|---|---|
| CelestialBody.non_rotating_reference_frame | Centro do corpo. X equatorial arbitrário, Y norte polar e Z equatorial fixo. Aproximação inercial local de dois corpos. A origem acelera no sistema maior. |
| CelestialBody.reference_frame | Centro do corpo. X equador a 0°, Y polo norte, Z equador a 90° leste. Gira com o astro. |
| Vessel.surface_reference_frame | Centro de massa. Vertical para fora, norte tangente, leste tangente. |
| Vessel.reference_frame | Centro de massa. Direita, frente, baixo. A orientação depende do ponto de controle. |

As bases espaciais do KSP são canhotas. A API descreve o vetor de velocidade angular pela regra da mão direita. Em Kerbin foi observado Y negativo para o vetor no frame não rotativo e velocidade escalar positiva. Preservar o sinal retornado. Não trocar o sinal de todos os vetores por analogia. Para converter à base destra de um consumidor, explicitar a reflexão e distinguir vetores polares de axiais.

Latitude φ positiva ao norte e longitude λ positiva a leste. Na base rotativa, as linhas de projeção para vertical, norte e leste de physics.local são respectivamente

    ( cosφ cosλ, sinφ,  cosφ sinλ)
    (−sinφ cosλ, cosφ, −sinφ sinλ)
    (−sinλ,      0,     cosλ)

A inversa é a transposta. Essa mudança de base serve para componentes de uma direção na mesma época. Use transform_direction, transform_position e transform_velocity conforme a grandeza. A transformação de velocidade precisa da posição e do movimento relativo dos referenciais. Guarde rotações de peças como quaternions xyzw no veículo. Para atitude local use frente e direita transformadas como no navball. Euler perde unicidade na vertical. Nos polos a longitude escolhida determina a base tangente.

ASL mede altura em relação ao raio de referência. AGL depende da superfície local, inclusive água. Distinguir bedrock_altitude do terreno submerso. Velocidade orbital é relativa ao corpo não rotativo, velocidade de superfície ao rotativo e velocidade aerodinâmica ao ar local. Prógrado é a velocidade normalizada no referencial escolhido, retrógrado seu oposto. Ambos são indefinidos com velocidade zero. O futuro planejador considerará latitude, rotação, inclinação desejada e objetivo, sem presumir direção leste.

Na ASA-005 pausada, a projeção das três direções unitárias do corpo para a base local diferiu de SpaceCenter.transform_direction por menos de 9,3 × 10⁻⁸ em norma. Ensaio pontual, sem validação nos polos ou em movimento.
