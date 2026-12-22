# Dados das abas Dimensões e Estruturas da wiki (usados pelo gerar_wiki.py).
# Criaturas: (nome, chave do card na aba Criaturas ou None quando ainda não tem card).

DIMENSOES = [
    {
        'key': 'forja-primordial',
        'name': 'Forja Primordial',
        'icon': 'magicblocks:ember_heart',
        'enter': ('Vá até <b>A Forja</b>, uma estrutura rara do Vazio, e jogue um <b>Coração da Luz</b> (cai da Guardiã do Sol) na fornalha '
                  'de lava (o 3x3 de lava): a lava vira o <b>Portal da Forja</b>. Do outro lado você chega ao lado do portal de volta, '
                  'que leva para perto da fornalha.'),
        'about': ('Uma dimensão de planícies sempre de dia, com céu azul e nuvens, mas no lugar do sol há um <b>sol gigante em colapso</b>. '
                  'Por baixo da grama fica a <b>Pedra da Forja</b>, dura como obsidiana e rica em veios de minério.'),
        'biomes': [
            ('Planícies Vermelhas', 'Grama Vermelha e raízes carmesim, com árvores de Madeira Densa espalhadas.',
             [('Anão', 'anao'), ('Javali de Brasa', 'javali-de-brasa')]),
            ('Bosque Denso', 'Muitas árvores de Madeira Densa juntas.', [('Anão', 'anao'), ('Javali de Brasa', 'javali-de-brasa')]),
            ('Ermos Vulcânicos', 'Terreno vulcânico com os vulcões gigantes de basalto e pedra-negra.',
             [('Anão', 'anao'), ('Javali de Brasa', 'javali-de-brasa')]),
            ('Montanhas de Minerais', 'Picos pontudos de Pedra da Forja recheados de veios de minério do Overworld, da Forja e do Vazio; '
             'alguns ficam à mostra na encosta.', [('Anão', 'anao'), ('Javali de Brasa', 'javali-de-brasa')]),
        ],
        'structures': ['forja-vulcanica', 'arena-herfestus'],
    },
    {
        'key': 'nether',
        'name': 'Nether',
        'icon': 'magicblocks:penitent_spawn_egg',
        'enter': 'Pelo portal do Nether de sempre. O mod acrescenta dois biomas que aparecem misturados aos do Nether.',
        'about': ('Além dos biomas novos, o <b>Zumbi de Fogo</b> e o <b>Espírito do Fogo</b> também aparecem no Nether.'),
        'biomes': [
            ('Jardim das Almas Penitentes', 'Relva azulada, flores que brilham, árvores penitentes com lanternas de alma, cemitérios com lápides, '
             'correntes pendendo do teto, estátuas e uma capela em ruínas. Os Penitentes só atacam quem está de armadura.',
             [('Penitente', 'penitente'), ('Carcereiro', 'carcereiro'), ('A Morte (chefe, na Prisão das Almas)', 'morte'),
              ('Enderman, Ghast, Esqueleto e Lavagante', None)]),
            ('Lagos de Lava', 'Uma megaplanície de lagos rasos de lava com trilhas de crosta resfriada, pilares de basalto até o teto, '
             'costelas gigantes meio afundadas, <b>Flores de Brasa</b> que brilham na beira dos lagos e <b>Gêiseres de Lava</b>: '
             'roncam como aviso e, 1,5 s depois, cospem uma coluna de lava que joga para o alto e queima.',
             [('Garça de Cinzas: pacífica, anda nos lagos e pesca na lava; voa para longe se você chegar perto sem se agachar', None),
              ('Salamandra de Vidro: neutra, anda sobre a lava; com água vira estátua de obsidiana por 10 s e a picareta tira vidro dela', None),
              ('Borbulha: bolha de lava viva que nasce em bando dos gêiseres e estoura perto do alvo, queimando e empurrando', None),
              ('Blaze, Cubo de Magma e Lavagante', None)]),
        ],
        'structures': ['prisao-das-almas'],
    },
    {
        'key': 'o-vazio',
        'name': 'O Vazio',
        'icon': 'magicblocks:gray_grass',
        'enter': ('Só pelo <b>void do Overworld</b>: quem cair e passar da <b>camada -100</b> vai para lá, antes do dano do void normal. '
                  'O ar do Vazio machuca: proteja-se com peças que resistem ao void (veja abaixo).'),
        'about': 'Uma dimensão de ilhas flutuantes cinzentas embaixo do mundo, com minérios, criaturas e chefes próprios.',
        'biomes': [
            ('Planícies do Vazio', 'Ilhas enormes e inteiras.',
             [('Água-viva do Vazio', 'agua-viva-do-vazio'), ('Mariposa Cinzenta', 'mariposas'), ('Sombra Errante', 'sombra-errante'),
              ('Devorador', 'devorador'), ('Colosso Fraturado (raro)', 'colosso-fraturado')]),
            ('Abismos do Vazio', 'As mesmas planícies cortadas por ravinas até o fundo.',
             [('Água-viva do Vazio', 'agua-viva-do-vazio'), ('Mariposa Cinzenta', 'mariposas'), ('Sombra Errante', 'sombra-errante'),
              ('Devorador', 'devorador')]),
            ('Ilhas do Vazio', 'Várias ilhas separadas.',
             [('Água-viva do Vazio', 'agua-viva-do-vazio'), ('Mariposa Cinzenta', 'mariposas'), ('Sombra Errante', 'sombra-errante'),
              ('Devorador', 'devorador')]),
            ('Planícies de Luz', 'Douradas e iluminadas: árvores e arbustos dourados, Gira-Sóis, o raro Minério de Metal do Sol e o Templo Solar.',
             [('Mariposas (cinzenta e brilhante)', 'mariposas'), ('Lesma Estelar', 'lesma-estelar'), ('Água-viva do Vazio', 'agua-viva-do-vazio'),
              ('Sombra Errante', 'sombra-errante')]),
            ('Pântano Abissal', 'Floresta de mangues com raízes sobre lama funda, lagos roxos com algas e vitórias-régias, manchas de sculk, '
             'carpete de musgo, ametistas e líquen brilhante.',
             [('Lesma Estelar', 'lesma-estelar'), ('Colosso Fraturado (raro)', 'colosso-fraturado'), ('Mariposa Cinzenta', 'mariposas'),
              ('Água-viva do Vazio', 'agua-viva-do-vazio'), ('Sombra Errante', 'sombra-errante')]),
        ],
        'extra': ('Em qualquer lugar do Vazio a <a href="criaturas.html#eclipse-wyrm">Wyvern do Eclipse</a> pode aparecer voando, e no céu de '
                  'todos os biomas surgem as <b>Ruínas Flutuantes</b>.'),
        'structures': ['a-forja', 'toca-do-abismo', 'templo-solar', 'ruinas-flutuantes', 'arena-do-pantano', 'ilha-do-rei-das-wyverns'],
    },
]

# Estruturas. 'entry' = id do item da entrada da wiki com tudo; 'mob' = card da aba Criaturas.
# 'group' agrupa a lista (Superfície, Oceano, Céu, Vazio, Forja Primordial, Nether).
ESTRUTURAS = [
    # ---- Superfície
    {'key': 'torre-arcana', 'name': 'Torre Arcana', 'icon': 'magicblocks:arcane_sentinel_spawn_egg', 'group': 'Superfície',
     'where': 'Qualquer bioma do Overworld (rara).', 'entry': 'magicblocks:arcane_sentinel_spawn_egg', 'mob': 'sentinela-arcana',
     'about': 'Torre de três andares com a <b>Sentinela Arcana</b> (chefe) no topo aberto, guardando um baú.'},
    {'key': 'masmorra-elemental', 'name': 'Masmorra Elemental', 'icon': 'minecraft:spawner', 'group': 'Superfície',
     'where': 'Subterrânea, entre as camadas -30 e 20, em qualquer bioma da Superfície (rara).', 'entry': 'minecraft:spawner',
     'about': 'Corredores com geradores de criaturas elementais e baús de tesouro.'},
    {'key': 'ruinas-elementais', 'name': 'Ruínas Elementais', 'icon': 'magicblocks:fire_block', 'group': 'Superfície',
     'where': 'Espalhadas pelo mundo, uma por elemento.', 'mob': 'golem-elemental',
     'about': 'Clique no <b>Pedestal</b> com o Bloco Mágico do elemento (ele não é gasto) para chamar o <b>Golem Elemental</b>.'},
    {'key': 'acampamento', 'name': 'Acampamento', 'icon': 'minecraft:iron_sword', 'group': 'Superfície',
     'where': 'Planícies e planícies de girassol.', 'entry': 'minecraft:iron_sword',
     'about': 'Barracas com o <b>Mestre Andarilho</b> (treinos de espada, lança e adaga) e o <b>Caçador</b>.'},
    {'key': 'covil-do-lobisomem', 'name': 'Covil do Lobisomem', 'icon': 'magicblocks:alpha_werewolf_spawn_egg', 'group': 'Superfície',
     'where': 'Taigas de pinheiros e de abetos gigantes.', 'entry': 'magicblocks:alpha_werewolf_spawn_egg', 'mob': 'lobisomem-alfa',
     'about': 'Caverna funda com ossos, caveiras e baú, onde dorme o <b>Lobisomem Alfa</b> (chefe).'},
    {'key': 'arena-do-alfa', 'name': 'Arena do Alfa', 'icon': 'magicblocks:alpha_werewolf_spawn_egg', 'group': 'Superfície',
     'where': 'Savanas.', 'entry': 'magicblocks:alpha_werewolf_spawn_egg', 'mob': 'lobisomem-alfa',
     'about': 'A versão ao ar livre do covil: outro lugar onde o <b>Lobisomem Alfa</b> espera.'},
    {'key': 'aldeia-goblin', 'name': 'Aldeia Goblin', 'icon': 'magicblocks:goblin_spawn_egg', 'group': 'Superfície',
     'where': 'Savanas e taigas (geradas como as vilas).', 'entry': 'magicblocks:goblin_spawn_egg', 'mob': 'goblin',
     'about': 'Casas de goblins que negociam em Moedas de Madeira e, no meio, o <b>Salão do Rei</b> com o <b>Rei Goblin</b> (chefe).'},
    {'key': 'dojo-do-ronin', 'name': 'Dojo do Ronin', 'icon': 'magicblocks:ronin_spawn_egg', 'group': 'Superfície',
     'where': 'Bosques de cerejeira.', 'entry': 'magicblocks:ronin_spawn_egg', 'mob': 'ronin',
     'about': 'Salão japonês aberto onde o <b>Ronin</b> dá as provas da espada. Só luta quando você aceita o desafio.'},
    {'key': 'arena-do-jonkey', 'name': 'Arena do Jonkey', 'icon': 'magicblocks:jonkey_spawn_egg', 'group': 'Superfície',
     'where': 'Florestas.', 'entry': 'magicblocks:jonkey_spawn_egg', 'mob': 'jonkey',
     'about': 'A arena do <b>Jonkey</b>, o gorila que ensina a transformação do Colar de Primata.'},
    {'key': 'estande-do-cappy', 'name': 'Estande de Tiro do Cappy', 'icon': 'magicblocks:cappy_spawn_egg', 'group': 'Superfície',
     'where': 'Desertos.', 'entry': 'magicblocks:cappy_spawn_egg', 'mob': 'cappy',
     'about': 'Estande quadrado de tiro: o jogador fica no 3x3 do meio e o <b>Cappy</b> dá as provações do Atirador.'},
    {'key': 'caverna-de-esmeralda', 'name': 'Caverna de Esmeralda', 'icon': 'magicblocks:emerald_heart', 'group': 'Superfície',
     'where': 'Subterrânea (rara).',
     'about': 'Caverna de cristais de esmeralda com a <b>Esmeralda Colossal</b>. Despertada com a Picareta de Esmeralda no inventário, '
              'vem o <b>Príncipe das Esmeraldas</b>.'},
    {'key': 'ninho-das-renegadas', 'name': 'Ninho das Renegadas', 'icon': 'magicblocks:renegade_harpy_spawn_egg', 'group': 'Superfície',
     'where': 'No topo dos picos irregulares, congelados e pedregosos.',
     'about': 'Caverna escavada logo abaixo do cume, com túnel até uma plataforma de toldo vermelho na face sul: poleiros com estandartes, '
              'ninhos de feno, fogueira, lanternas em correntes, totem de ossos e um baú. Na encosta, um anel de 6 postes é o campo de treino. '
              'Moram ali de 3 a 5 <b>Harpias Renegadas</b> e a <b>Treinadora Renegada</b>, que dá três treinos de harpia '
              '(Caçada no Penhasco, Argolas do Pico e Duelo no Pico) e ensina o Grito da Tempestade, a Coroa de Vento, as Asas de Comando '
              'e a Forma Renegada.'},
    # ---- Oceano
    {'key': 'atol-do-kraken', 'name': 'Atol do Kraken', 'icon': 'magicblocks:kraken_whip', 'group': 'Oceano',
     'where': 'Oceanos profundos.', 'mob': 'kraken',
     'about': 'Um atol no meio do oceano profundo, a casa do <b>Kraken</b> (chefe).'},
    # ---- Céu
    {'key': 'reino-das-nuvens', 'name': 'Reino das Nuvens', 'icon': 'magicblocks:cloud_block', 'group': 'Céu',
     'where': 'Ilhas de nuvem no alto do céu do mundo normal (y 225), uma por região: sempre a <b>pelo menos 2000 blocos</b> uma da outra. '
              'O reino é construído quando alguém chega a 200 blocos dele; a Bússola Encantada de Estruturas aponta para o mais perto.',
     'about': 'Vila mística das harpias: praça da Árvore Celeste, casas redondas de cúpula azul, plantações de Baga-de-Nuvem, poleiros com '
              'ninhos e pontes até o <b>Palácio</b>, onde a <b>Rainha das Harpias</b> dá as Provas do Céu. Ilhas soltas de Cirrita em volta.'},
    # ---- Vazio
    {'key': 'a-forja', 'name': 'A Forja', 'icon': 'magicblocks:forge_bench', 'group': 'Vazio',
     'where': 'Ilhas, Planícies e Abismos do Vazio (rara, uns 2500 blocos uma da outra).', 'entry': 'magicblocks:forge_bench',
     'about': 'Muralha redonda de pedra negra com a fornalha grande, bigornas e baús. A fornalha de lava abre o portal da Forja Primordial.'},
    {'key': 'toca-do-abismo', 'name': 'Toca do Abismo', 'icon': 'magicblocks:void_leviathan_spawn_egg', 'group': 'Vazio',
     'where': 'Planícies, Abismos e Ilhas do Vazio.', 'entry': 'magicblocks:void_leviathan_spawn_egg', 'mob': 'leviata-do-vazio',
     'about': 'Arena redonda com um buraco muito fundo no meio: jogue uma <b>Estrela do Vazio</b> nele para chamar o <b>Leviatã do Vazio</b>.'},
    {'key': 'templo-solar', 'name': 'Templo Solar', 'icon': 'magicblocks:solar_empress_spawn_egg', 'group': 'Vazio',
     'where': 'Planícies de Luz (raro).', 'entry': 'magicblocks:solar_empress_spawn_egg', 'mob': 'guardia-do-sol',
     'about': 'Plataforma de quartzo e ouro com o <b>Núcleo Solar</b>: Asas de Mariposa nos pedestais e uma Alma Radiante no do meio '
              'chamam a <b>Guardiã do Sol</b>.'},
    {'key': 'ruinas-flutuantes', 'name': 'Ruínas Flutuantes', 'icon': 'magicblocks:void_shard', 'group': 'Vazio',
     'where': 'No céu de todos os biomas do Vazio.', 'entry': 'magicblocks:gray_grass',
     'about': 'Ilhotas de pedra com pilares quebrados, ligadas por correntes, com um baú de tesouros na do meio.'},
    {'key': 'arena-do-pantano', 'name': 'Arena do Pantan0', 'icon': 'magicblocks:pantano_spawn_egg', 'group': 'Vazio',
     'where': 'Pântano Abissal.', 'entry': 'magicblocks:pantano_spawn_egg', 'mob': 'pantano',
     'about': 'Tablado redondo do <b>Pantan0</b>: ele só luta com quem entrega uma sopa de cogumelos.'},
    {'key': 'ilha-do-rei-das-wyverns', 'name': 'Ilha do Rei das Wyverns', 'icon': 'magicblocks:wyvern_king_spawn_egg', 'group': 'Vazio',
     'where': 'Planícies do Vazio, isolada.', 'entry': 'magicblocks:wyvern_king_spawn_egg', 'mob': 'rei-das-wyverns',
     'about': 'Ilha redonda com uma caverna onde dorme o <b>Rei das Wyverns</b>: ponha o <b>Coração do Eclipse</b> no pedestal.'},
    # ---- Forja Primordial
    {'key': 'forja-vulcanica', 'name': 'Forja Vulcânica', 'icon': 'magicblocks:herfestus_hammer', 'group': 'Forja Primordial',
     'where': 'Bosque Denso e Ermos Vulcânicos.', 'mob': 'herfestus',
     'about': 'A forja dentro do vulcão, com a bigorna adormecida e o martelo do <b>Herfestus</b>.'},
    {'key': 'arena-herfestus', 'name': 'Arena da Forja Gigante', 'icon': 'magicblocks:herfestus_heart', 'group': 'Forja Primordial',
     'where': 'Todos os biomas da Forja Primordial.', 'mob': 'herfestus',
     'about': 'A arena do <b>Aprendiz de Herfestus</b>. Quando o martelo gigante esmaga o Aprendiz fortalecido, desce a '
              '<b>Herfestus, a Mestra da Forja</b>.'},
    # ---- Nether
    {'key': 'prisao-das-almas', 'name': 'Prisão das Almas', 'icon': 'magicblocks:soul_altar', 'group': 'Nether',
     'where': 'Jardim das Almas Penitentes (rara).', 'entry': 'magicblocks:soul_altar', 'mob': 'morte',
     'about': 'Construção de pedra-negra com o <b>Altar das Almas</b> no centro: clique com 4 Essências Penitentes para chamar a <b>Morte</b>.'},
]
