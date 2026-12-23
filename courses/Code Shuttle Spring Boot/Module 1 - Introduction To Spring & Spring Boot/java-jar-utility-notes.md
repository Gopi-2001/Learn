# Java JAR Files & the `jar` Utility — SDE-2 Notes

## 1. Quick Clarification: `java -jar` vs. `jar` Utility
* **`java -jar app.jar` (JVM Launcher):** Used to **execute** an executable JAR file inside the Java Virtual Machine.
* **`jar` Utility (`$JAVA_HOME/bin/jar`):** A JDK command-line archiving tool (built on ZIP/ZLIB) used to **package, inspect, extract, and update** `.jar` files—not to run them.

---

## 2. What is Inside a JAR File?
A **JAR (Java ARchive)** is a ZIP-format archive containing:
1. **Compiled bytecode:** `.class` files organized in package directory structures (`com/example/App.class`).
2. **Resources:** Configuration files (`application.yml`, `.properties`), static assets, templates, and SQL scripts.
3. **Metadata (`META-INF/`):**
   * `META-INF/MANIFEST.MF` — Defines entry points, classpath, versioning, and Spring Boot loader metadata.
   * `META-INF/services/` — Service Provider Interface (SPI) descriptors (used by JDBC drivers, SLF4J, Jackson modules).
   * `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports` — Spring Boot 3+ auto-configuration list.

---

## 3. Essential `jar` CLI Commands (Production & Debugging)

### Core Operation Flags
| Flag | Meaning | Example |
| :--- | :--- | :--- |
| `-c` | **C**reate a new archive | `jar -cf app.jar -C target/classes .` |
| `-t` | Lis**t** table of contents | `jar -tf app.jar` |
| `-x` | E**x**tract files from archive | `jar -xf app.jar BOOT-INF/classes/application.yml` |
| `-u` | **U**pdate an existing archive | `jar -uf app.jar application.yml` |
| `-v` | **V**erbose output (sizes, timestamps) | `jar -tvf app.jar` |
| `-f` | Specify archive **f**ile name | Required for file-based operations |
| `-e` | Set **e**ntry point (`Main-Class`) | `jar -cfe app.jar com.example.Main -C classes .` |
| `-0` | Store only (no ZIP compression) | Used for nested JARs inside Fat JARs |
| `-i` | Generate `INDEX.LIST` (legacy) | `jar -i app.jar` |

### High-Value SDE-2 Debugging One-Liners
* **Search for a specific class or dependency inside a JAR:**
  ```bash
  jar -tf app.jar | grep -i "DataSourceAutoConfiguration"
  ```
* **Extract only `MANIFEST.MF` or `application.yml` without unzipping the whole archive:**
  ```bash
  jar -xf app.jar META-INF/MANIFEST.MF
  cat META-INF/MANIFEST.MF
  ```
* **Inspect a class signature inside a JAR using `javap`:**
  ```bash
  javap -cp app.jar com.example.service.OrderService
  ```
* **Create an executable JAR with a custom `Main-Class`:**
  ```bash
  jar -cvfe my-app.jar com.example.Application -C target/classes .
  ```
* **Patch/update a config file inside an existing JAR:**
  ```bash
  jar -uvf app.jar BOOT-INF/classes/application-prod.yml
  ```

---

## 4. `META-INF/MANIFEST.MF` Rules & Pitfalls
The manifest file controls how the JVM and tools treat the JAR.

### Key Headers
* `Manifest-Version: 1.0`
* `Main-Class: com.example.Main` — Entry point invoked by `java -jar`.
* `Class-Path: lib/a.jar lib/b.jar` — Space-separated relative paths to external dependency JARs (ignored when using Spring Boot's custom loader).
* `Implementation-Title` / `Implementation-Version` — Read at runtime via `Package.getImplementationVersion()`.
* `Multi-Release: true` — Enables Multi-Release JAR (MRJAR) class loading per Java version.

### Critical `MANIFEST.MF` Formatting Gotchas (Classic Bugs)
1. **Trailing Newline Required:** The last line of `MANIFEST.MF` **must end with a newline (`\n`)**, or the JVM silently ignores that final header!
2. **72-Byte Line Length Limit:** Lines exceeding 72 bytes must wrap onto the next line starting with a single space (` `).
3. **Key-Value Space:** Must have a single space after the colon (`Main-Class: com.example.App`).

---

## 5. Standard JAR vs. Fat (Uber) JAR vs. Spring Boot Executable JAR

### A. Standard (Thin) JAR
* Contains **only** your compiled application classes and resources.
* External dependencies must be passed manually via `-cp` / `--class-path`:
  ```bash
  java -cp "app.jar:lib/*" com.example.Main
  ```

### B. Traditional Fat / Uber JAR (Maven Shade Plugin)
* Unpacks all dependency `.class` files and merges them into one flat JAR.
* **Risk:** **Resource shadowing / overwriting**—if two dependencies have `META-INF/services/...` or `application.properties` at the same path, one silently overwrites the other unless explicitly merged with resource transformers.

### C. Spring Boot Executable JAR (`spring-boot-maven-plugin`)
* Solves the nested-JAR problem without unpacking third-party JARs.
* **Internal Layout:**
  ```text
  my-spring-app.jar
  ├── META-INF/
  │   └── MANIFEST.MF                (Main-Class: org.springframework.boot.loader.launch.JarLauncher)
  ├── org/springframework/boot/loader/  (Spring Boot custom ClassLoader classes)
  └── BOOT-INF/
      ├── classes/                   (Your compiled code & resources)
      ├── lib/                       (Unmodified dependency .jar files stored with -0 / no compression)
      ├── classpath.idx              (Explicit deterministic classpath ordering)
      └── layers.idx                 (Docker layer optimization index)
  ```
* **How it runs:**
  1. `java -jar` launches `JarLauncher` (defined in `Main-Class`).
  2. `JarLauncher` creates a custom `LaunchedURLClassLoader` capable of reading nested JARs inside `BOOT-INF/lib/` directly from memory offsets (which is why nested JARs are stored uncompressed with `-0`).
  3. It invokes your actual application entry point (`Start-Class` in `MANIFEST.MF`).

---

## 6. Classpath & Execution Behavior (`-jar` vs. `-cp`)
* **Rule:** When you run `java -jar app.jar`, the JVM **completely ignores** the `-cp` / `-classpath` flag and the `CLASSPATH` environment variable.
* **How to add external JARs to a Spring Boot executable JAR:**
  Use `PropertiesLauncher` and `-Dloader.path`:
  ```bash
  java -Dloader.path=/opt/external-libs/ -cp app.jar org.springframework.boot.loader.launch.PropertiesLauncher
  ```

---

## 7. Multi-Release JARs (MRJAR — Java 9+)
Allows a single JAR to ship bytecode optimized for newer JVMs while maintaining backward compatibility with older JVMs.
```text
library.jar
├── com/example/Helper.class                  (Default: Java 8/11 compatible)
└── META-INF/
    ├── MANIFEST.MF                           (Contains: Multi-Release: true)
    └── versions/
        ├── 17/com/example/Helper.class       (Loaded when running on Java 17+)
        └── 21/com/example/Helper.class       (Loaded when running on Java 21+)
```
* Created with `--release`:
  ```bash
  jar --create --file library.jar --main-class com.example.Main -C classes-11 . --release 17 -C classes-17 .
  ```

---

## 8. Security & Integrity: `jarsigner` & Sealing
* **JAR Signing (`jarsigner`):** Cryptographically signs JAR contents (`META-INF/*.SF`, `*.RSA`/`.EC`) to verify publisher authenticity and detect tampering.
* **Package Sealing (`Sealed: true` in `MANIFEST.MF`):** Ensures all classes within a given Java package must be loaded from the **same JAR file**, preventing split-package spoofing attacks.

---

## 9. SDE-2 Docker & Production Best Practices
1. **Extract Layered JARs in Docker:** Never `COPY target/app.jar app.jar` as a single monolithic layer in production Dockerfiles—every 1-line code change forces re-pushing 50–100 MB of unchanged dependencies. Use Spring Boot's `layertools` to separate `dependencies`, `spring-boot-loader`, `snapshot-dependencies`, and `application` into distinct Docker layers.
2. **Verify `NoClassDefFoundError` / `ClassNotFoundException`:** Use `jar -tf` + `grep` to confirm whether a class is missing from `BOOT-INF/lib/` or duplicated across conflicting versions.
3. **Avoid Hardcoding Secrets Inside JARs:** Anyone with `jar -xf` or `unzip` can read `BOOT-INF/classes/application.yml` in seconds. Inject secrets via environment variables, Kubernetes Secrets, or AWS Secrets Manager.
