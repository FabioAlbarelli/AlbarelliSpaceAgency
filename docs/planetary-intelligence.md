# Planetary Intelligence · 0.3.1

A inspeção web percorre SpaceCenter.bodies no universo atual. Cada entrada conserva a chave do catálogo, nome, astro principal via orbit.body e satellites. Não há lista fixa de destinos. A identidade de um corpo depende do catálogo e do perfil de mods. Comparações entre instalações exigem conferir esse contexto.

## Dados do kRPC 0.8.0

| Grupo | Acesso em CelestialBody | Unidade ou contexto |
|---|---|---|
| Corpo | name, is_star, mass, equatorial_radius, gravitational_parameter, surface_gravity | texto, booleano, kg, m, m³/s² e m/s² |
| Rotação | rotational_period, rotational_speed, rotation_angle, angular_velocity(non_rotating_reference_frame) | s, rad/s, rad, vetor rad/s |
| Ambiente | has_atmosphere, atmosphere_depth, has_atmospheric_oxygen, has_ocean, has_solid_surface, sphere_of_influence | indicadores e limites em m |
| Órbita | semi_major_axis, eccentricity, inclination, longitude_of_ascending_node, argument_of_periapsis, mean_anomaly_at_epoch, epoch, period | m, adimensional, rad e s |

Órbita ou corpo principal podem faltar na estrela central. Valores não finitos, inclusive uma esfera de influência infinita, são indisponíveis no JSON. A presença de oxigênio atmosférico não equivale à concentração.

## Consultas

Em Engenharia, defina altitude ASL em metros e latitude e longitude em graus. Na inspeção automática a coordenada inicial é 0°, 0° e o nível adicional é 0 m. Isso identifica um ponto de consulta, independente da nave. A mesma posição geográfica é consultada em todos os corpos com atmosfera. Os níveis são zero, quartos da altura da atmosfera, topo e altura solicitada sem repetições. Sem atmosfera a lista fica vazia. Consulte has_atmosphere para distinguir ausência de desconhecimento.

- pressure_at(h) retorna Pa. Sob o nível do oceano pode incluir pressão da água.
- density_at(h) em kg/m³ é aproximação da própria API. Não inclui toda a variação térmica.
- position_at_altitude usa latitude e longitude em graus e o frame rotativo. atmospheric_density_at_position e temperature_at usam esse vetor, a época do jogo e o mesmo frame para retornar kg/m³ e K. A disponibilidade por posição não implica consulta futura arbitrária.
- Flight.speed_of_sound está disponível junto à nave, em m/s. Não há velocidade do som geral por ponto neste perfil. Não se extrapola com uma atmosfera exponencial.

A [base matemática](architecture/reference-frames.md) usa raio equatorial R, parâmetro μ, latitude φ e velocidade angular ω. Escape √(2μ/R), circular √(μ/R) e velocidade tangencial |ω|R cos φ são referências ideais em m/s na superfície esférica. Não levam em conta colisão com relevo, arrasto ou trajetória viável. Consulte o [esquema local](vehicle-intelligence.md) para reutilizar as medições.

Desde a 0.3.2, **Perfil detalhado** solicita 41 níveis equidistantes do corpo atual, além da altura solicitada quando distinta. Perfis padrão permanecem inalterados. A consulta adicional só é feita sob demanda no vínculo existente. [Uso no modelo](flight-dynamics.md).
