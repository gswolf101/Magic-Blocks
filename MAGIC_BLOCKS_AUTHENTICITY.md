# Magic & Blocks — autoria e autenticidade

Magic & Blocks é criado por **gswolf101**. Identificador do projeto: `MB-5AC66B4F-47E6-421F-B369-9880FE9E6BFD`. Ele aparece no `mods.toml` e no `META-INF/MANIFEST.MF` de todo jar oficial.

## Como conferir se um jar é oficial

Cada versão oficial vem com dois arquivos ao lado do jar:

- `magicblocks-<versão>-1.20.1.jar.mbmanifest`: o SHA-256 de cada arquivo dentro do jar.
- `magicblocks-<versão>-1.20.1.jar.mbsig`: a assinatura digital Ed25519 desse manifesto.

Coloque os três na mesma pasta e rode (Java 17 ou mais novo, sem instalar nada):

```
java authenticity/MagicBlocksAuth.java verificar magicblocks-<versão>-1.20.1.jar
```

- `OK`: o conteúdo é exatamente o da versão oficial.
- `FALHOU`: o jar foi modificado ou não é oficial. A ferramenta lista os arquivos que diferem.

A ferramenta não usa a internet e não coleta nada.

## Chaves

| Versões | Chave pública Ed25519 (X.509, Base64) | Impressão digital |
|---|---|---|
| 1.0.287 em diante | `MCowBQYDK2VwAyEApBif5vVkZOJ1h7A1/Uv53At4SgDnyeVIBlBhItGzBJU=` | `89f20d28ca41232a` |
| 1.0.266 a 1.0.286 | chave perdida | — |

A chave das versões 1.0.266 a 1.0.286 se perdeu junto com o código original. Uma chave nova foi criada em 07/12/2026, e as assinaturas dessas versões não podem mais ser conferidas.

## Para o autor

- `java authenticity/MagicBlocksAuth.java assinar build/magicblocks-<versão>-1.20.1.jar` cria o `.mbmanifest` e o `.mbsig`. Copie os dois para `authenticity/assinaturas/`.
- A chave privada fica em `%USERPROFILE%\.magicblocks\magicblocks-ed25519-privada.txt`. Outro caminho pode ser indicado pela variável `MAGICBLOCKS_KEY`. **Ela nunca entra em repositório. Guarde uma cópia de segurança fora do computador.**
- `gerar-chave` não sobrescreve uma chave que já existe.
