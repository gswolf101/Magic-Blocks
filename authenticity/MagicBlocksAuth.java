import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.KeyFactory;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.MessageDigest;
import java.security.PrivateKey;
import java.security.PublicKey;
import java.security.Signature;
import java.security.spec.PKCS8EncodedKeySpec;
import java.security.spec.X509EncodedKeySpec;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Enumeration;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.jar.JarFile;
import java.util.jar.Manifest;
import java.util.zip.ZipEntry;

/**
 * Magic & Blocks - autoria e autenticidade.
 *
 * Gera o manifesto SHA-256 de um jar do mod (hash de cada arquivo dentro dele) e assina o manifesto
 * com Ed25519. Qualquer pessoa pode verificar com a chave publica que vem embutida aqui.
 * Nao usa rede. Precisa de Java 17 ou mais novo, sem bibliotecas.
 *
 *   java MagicBlocksAuth.java verificar magicblocks-X-1.20.1.jar      (procura o .mbmanifest e o .mbsig ao lado)
 *   java MagicBlocksAuth.java assinar   magicblocks-X-1.20.1.jar      (so o autor: precisa da chave privada)
 *   java MagicBlocksAuth.java gerar-chave                            (so o autor: cria um par novo)
 *
 * A chave privada fica em %USERPROFILE%\.magicblocks\ (ou no caminho da variavel MAGICBLOCKS_KEY)
 * e nunca entra em repositorio.
 */
public class MagicBlocksAuth {
   static final String PROJECT_ID = "MB-5AC66B4F-47E6-421F-B369-9880FE9E6BFD";
   static final String AUTHOR = "gswolf101";

   /**
    * Chave publica oficial (X.509, Base64), criada em 07/12/2026. Impressao digital 89f20d28ca41232a.
    * Vale a partir da versao 1.0.287. A chave das versoes 1.0.266 a 1.0.286 foi perdida.
    */
   static final String PUBLIC_KEY = "MCowBQYDK2VwAyEApBif5vVkZOJ1h7A1/Uv53At4SgDnyeVIBlBhItGzBJU=";

   public static void main(String[] args) throws Exception {
      if (args.length == 0) {
         usage();
         return;
      }

      switch (args[0]) {
         case "gerar-chave" -> generate();
         case "assinar" -> {
            need(args, 2);
            sign(Paths.get(args[1]));
         }
         case "verificar" -> {
            need(args, 2);
            System.exit(verify(Paths.get(args[1])) ? 0 : 1);
         }
         case "chave" -> System.out.println(PUBLIC_KEY + "\nImpressao digital: " + fingerprint(PUBLIC_KEY));
         default -> usage();
      }
   }

   static void usage() {
      System.out.println("Uso: java MagicBlocksAuth.java verificar <jar> | assinar <jar> | gerar-chave | chave");
   }

   static void need(String[] args, int n) {
      if (args.length < n) {
         usage();
         System.exit(2);
      }
   }

   static Path privateKeyPath() {
      String env = System.getenv("MAGICBLOCKS_KEY");
      if (env != null && !env.isBlank()) {
         return Paths.get(env);
      }

      return Paths.get(System.getProperty("user.home"), ".magicblocks", "magicblocks-ed25519-privada.txt");
   }

   static void generate() throws Exception {
      Path priv = privateKeyPath();
      if (Files.exists(priv)) {
         System.out.println("Ja existe uma chave privada em " + priv + ". Nada foi feito.");
         System.exit(1);
      }

      KeyPair kp = KeyPairGenerator.getInstance("Ed25519").generateKeyPair();
      String pub = Base64.getEncoder().encodeToString(kp.getPublic().getEncoded());
      Files.createDirectories(priv.getParent());
      Files.writeString(
         priv,
         "# Magic & Blocks - chave PRIVADA Ed25519 (PKCS#8, Base64). NAO compartilhe e faca backup.\n"
            + "# Publica: " + pub + "\n"
            + Base64.getEncoder().encodeToString(kp.getPrivate().getEncoded()) + "\n"
      );
      System.out.println("Chave privada salva em " + priv);
      System.out.println("Chave publica (cole em PUBLIC_KEY):\n" + pub);
      System.out.println("Impressao digital: " + fingerprint(pub));
   }

   static PrivateKey loadPrivate() throws Exception {
      Path priv = privateKeyPath();
      if (!Files.exists(priv)) {
         throw new IllegalStateException("Chave privada nao encontrada em " + priv);
      }

      String b64 = null;
      for (String line : Files.readAllLines(priv)) {
         if (!line.isBlank() && !line.startsWith("#")) {
            b64 = line.trim();
         }
      }

      return KeyFactory.getInstance("Ed25519").generatePrivate(new PKCS8EncodedKeySpec(Base64.getDecoder().decode(b64)));
   }

   static PublicKey loadPublic() throws Exception {
      return KeyFactory.getInstance("Ed25519").generatePublic(new X509EncodedKeySpec(Base64.getDecoder().decode(PUBLIC_KEY)));
   }

   static String fingerprint(String pubB64) throws Exception {
      byte[] h = MessageDigest.getInstance("SHA-256").digest(Base64.getDecoder().decode(pubB64));
      return HexFormat.of().formatHex(h, 0, 8);
   }

   static String sha256(byte[] data) throws Exception {
      return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data));
   }

   /** Hash de cada arquivo dentro do jar (pastas ignoradas), em ordem de nome. */
   static Map<String, String> entries(Path jar) throws Exception {
      Map<String, String> out = new TreeMap<>();
      try (JarFile z = new JarFile(jar.toFile(), false)) {
         Enumeration<? extends ZipEntry> en = z.entries();
         while (en.hasMoreElements()) {
            ZipEntry e = en.nextElement();
            if (!e.isDirectory()) {
               try (InputStream is = z.getInputStream(e)) {
                  out.put(e.getName(), sha256(is.readAllBytes()));
               }
            }
         }
      }

      return out;
   }

   static String jarVersion(Path jar) throws Exception {
      try (JarFile z = new JarFile(jar.toFile(), false)) {
         Manifest m = z.getManifest();
         if (m == null) {
            return "?";
         }

         String id = m.getMainAttributes().getValue("MagicBlocks-Project-Id");
         if (!PROJECT_ID.equals(id)) {
            throw new IllegalStateException("O jar nao tem o identificador do projeto Magic & Blocks (" + id + ")");
         }

         return m.getMainAttributes().getValue("Implementation-Version");
      }
   }

   static Path sibling(Path jar, String ext) {
      return jar.resolveSibling(jar.getFileName().toString() + ext);
   }

   static void sign(Path jar) throws Exception {
      PrivateKey key = loadPrivate();
      Map<String, String> files = entries(jar);
      StringBuilder sb = new StringBuilder();
      sb.append("Magic & Blocks - manifesto de autenticidade\n");
      sb.append("Projeto: ").append(PROJECT_ID).append('\n');
      sb.append("Autor: ").append(AUTHOR).append('\n');
      sb.append("Versao: ").append(jarVersion(jar)).append('\n');
      sb.append("Jar-SHA256: ").append(sha256(Files.readAllBytes(jar))).append('\n');
      sb.append("Chave: ").append(fingerprint(PUBLIC_KEY)).append('\n');
      sb.append("Arquivos: ").append(files.size()).append('\n');
      files.forEach((name, h) -> sb.append(h).append("  ").append(name).append('\n'));
      byte[] manifest = sb.toString().getBytes(StandardCharsets.UTF_8);

      Signature s = Signature.getInstance("Ed25519");
      s.initSign(key);
      s.update(manifest);
      byte[] sig = s.sign();

      // confere que a chave privada corresponde a chave publica embutida
      Signature v = Signature.getInstance("Ed25519");
      v.initVerify(loadPublic());
      v.update(manifest);
      if (!v.verify(sig)) {
         throw new IllegalStateException("A chave privada nao corresponde a PUBLIC_KEY desta ferramenta");
      }

      Files.write(sibling(jar, ".mbmanifest"), manifest);
      Files.writeString(sibling(jar, ".mbsig"), Base64.getEncoder().encodeToString(sig) + "\n");
      System.out.println("Assinado: " + sibling(jar, ".mbmanifest").getFileName() + " e " + sibling(jar, ".mbsig").getFileName());
   }

   static boolean verify(Path jar) throws Exception {
      Path mf = sibling(jar, ".mbmanifest");
      Path sg = sibling(jar, ".mbsig");
      if (!Files.exists(mf) || !Files.exists(sg)) {
         System.out.println("FALHOU: faltam " + mf.getFileName() + " e/ou " + sg.getFileName() + " ao lado do jar.");
         return false;
      }

      byte[] manifest = Files.readAllBytes(mf);
      Signature v = Signature.getInstance("Ed25519");
      v.initVerify(loadPublic());
      v.update(manifest);
      if (!v.verify(Base64.getDecoder().decode(Files.readString(sg).trim()))) {
         System.out.println("FALHOU: a assinatura do manifesto nao e da chave oficial do Magic & Blocks.");
         return false;
      }

      Map<String, String> expected = new TreeMap<>();
      String jarHash = null;
      String version = null;
      for (String line : new String(manifest, StandardCharsets.UTF_8).split("\n")) {
         if (line.startsWith("Jar-SHA256: ")) {
            jarHash = line.substring(12);
         } else if (line.startsWith("Versao: ")) {
            version = line.substring(8);
         } else if (line.length() > 66 && line.charAt(64) == ' ' && line.charAt(65) == ' ') {
            expected.put(line.substring(66), line.substring(0, 64));
         }
      }

      Map<String, String> actual = entries(jar);
      List<String> problems = new ArrayList<>();
      for (Map.Entry<String, String> e : expected.entrySet()) {
         String h = actual.get(e.getKey());
         if (h == null) {
            problems.add("faltando: " + e.getKey());
         } else if (!h.equals(e.getValue())) {
            problems.add("alterado: " + e.getKey());
         }
      }

      for (String name : actual.keySet()) {
         if (!expected.containsKey(name)) {
            problems.add("a mais:   " + name);
         }
      }

      if (!problems.isEmpty()) {
         System.out.println("FALHOU: o jar nao e o da versao oficial " + version + ".");
         problems.stream().limit(30).forEach(p -> System.out.println("  " + p));
         if (problems.size() > 30) {
            System.out.println("  ... e mais " + (problems.size() - 30));
         }

         return false;
      }

      boolean same = sha256(Files.readAllBytes(jar)).equals(jarHash);
      System.out.println("OK: Magic & Blocks " + version + ", autor " + AUTHOR + ", projeto " + PROJECT_ID + ".");
      System.out.println("    Assinatura Ed25519 valida (chave " + fingerprint(PUBLIC_KEY) + "), " + actual.size() + " arquivos conferidos.");
      if (!same) {
         System.out.println("    Obs.: o jar foi reempacotado, mas o conteudo e identico ao oficial.");
      }

      return true;
   }
}
