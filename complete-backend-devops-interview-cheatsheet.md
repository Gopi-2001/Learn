# Complete Backend & DevOps Interview Cheat Sheet & Curated Reading List

A single, consolidated reference covering **Java**, **Spring**, **Spring Data & JPA**, **Spring Security**, **Databases (SQL, MongoDB & Optimization)**, **Docker**, **Kubernetes**, and **AWS**—combining quick-revision notes with curated GitHub/web cheat sheet links.

---

## 1. Java

### Quick Notes
* **JVM / JRE / JDK:** JDK = JRE + dev tools (`javac`); JRE = JVM + core libraries; JVM executes bytecode.
* **Memory Model:** Heap (objects, shared across threads, GC-managed) vs. Stack (method frames, local primitives/references, thread-isolated) vs. Metaspace (class metadata, native memory).
* **Immutability & Strings:** String Pool lives in Heap; `String` is immutable (thread-safe, caches hashcode); use `StringBuilder` (single-threaded) or `StringBuffer` (synchronized) for mutations.
* **Collections & `HashMap` Internals:** Array of buckets -> LinkedList -> Balanced Red-Black Tree when bucket size >= 8 (and table capacity >= 64). Always override both `equals()` and `hashCode()`.
* **Multithreading & Concurrency:**
  * `volatile`: Guarantees visibility across threads (reads/writes from main memory), not atomicity.
  * `synchronized` vs. `ReentrantLock`: `ReentrantLock` adds `tryLock()`, fairness, and interruptible lock acquisition.
  * `CompletableFuture`: Non-blocking async pipelines (`supplyAsync`, `thenApply`, `thenCompose`, `allOf`).
* **Java 8+ Essentials:** Functional interfaces (`Predicate`, `Function`, `Consumer`, `Supplier`), Streams (`filter`, `map`, `flatMap`, `collect`), `Optional` (avoid `NullPointerException`).

### Curated Reading Links
* **in28minutes Java Cheat Sheet:** https://github.com/in28minutes/JavaInterviewQuestionsAndAnswers
* **yungnickyoung Java Cheatsheet (JVM, Collections, Multithreading):** https://github.com/yungnickyoung/Java-Cheatsheet
* **Devinterview.io 100 Java Interview Questions:** https://github.com/Devinterview-io/java-interview-questions

---

## 2. Spring & Spring Boot

### Quick Notes
* **IoC & Dependency Injection:**
  * **Constructor DI (Recommended):** Allows `final` (immutable) fields, enforces required dependencies at creation, fails fast on circular dependencies, and makes plain unit testing trivial (`new Service(mockRepo)`). `@Autowired` is optional on single-constructor classes (Spring 4.3+).
  * **Setter DI:** Use only for genuinely optional dependencies.
  * **Field DI:** Avoid in production code (hides coupling, breaks immutability, requires reflection in tests).
* **Bean Creation & Stereotypes:**
  * `@Component` (generic), `@Service` (business logic), `@Repository` (DAO + DB exception translation), `@Controller` (MVC views), `@RestController` (`@Controller` + `@ResponseBody`).
  * `@Configuration` + `@Bean`: Factory blueprint for manual bean instantiation (ideal for third-party classes). Uses CGLIB subclass proxying (`proxyBeanMethods = true`) by default so inter-bean method calls return the managed singleton bean.
* **Bean Scopes:** `singleton` (default, one per container), `prototype` (new instance per request), `request`, `session`.
* **Resolving Multiple Beans:** `@Primary` sets a default candidate; `@Qualifier("beanName")` picks an exact bean.
* **`CommandLineRunner` vs. `ApplicationRunner`:** Both run once right after `ApplicationContext` initialization; `CommandLineRunner` passes raw `String... args`, while `ApplicationRunner` parses structured `ApplicationArguments`.
* **Key Annotations:** `@SpringBootApplication` = `@Configuration` + `@EnableAutoConfiguration` + `@ComponentScan`. Use `@ControllerAdvice` + `@ExceptionHandler` for global REST error handling.

### Curated Reading Links
* **RohanVishwakarma001 Spring Boot Complete Cheat Sheet:** https://github.com/RohanVishwakarma001/Spring-Boot-Complete-Cheat-sheet/blob/main/springboot-cheatsheet.md
* **Tech Triber Spring Boot Annotations Cheat Sheet:** https://www.techtriber.com/blog/spring-boot-annotations-cheat-sheet
* **cherkavi Spring Cheat Sheet:** https://github.com/cherkavi/cheat-sheet/blob/master/spring-cheat-sheet.md
* **JRebel Spring Annotations Cheat Sheet:** https://www.jrebel.com/blog/spring-annotations-cheat-sheet

---

## 3. Spring Data & JPA

### Quick Notes
* **Entity Lifecycle States:** `Transient` (new, not tracked) -> `Managed/Persistent` (tracked in Persistence Context) -> `Detached` (session closed) -> `Removed` (scheduled for `DELETE`).
* **Fetch Types:**
  * `@OneToMany` / `@ManyToMany` default to **`LAZY`** (recommended).
  * `@ManyToOne` / `@OneToOne` default to **`EAGER`**—explicitly override to `FetchType.LAZY` to prevent unintended joins.
* **Solving the N+1 Query Problem:**
  * Use JPQL `JOIN FETCH` (`SELECT o FROM Order o JOIN FETCH o.items`).
  * Use `@EntityGraph(attributePaths = {"items"})` on repository methods.
  * Configure `@BatchSize(size = 25)` for batch loading.
* **`@Transactional` Pitfalls:**
  * Uses CGLIB proxies—calling a `@Transactional` method from another method **inside the same class** (`this.myMethod()`) bypasses the proxy and ignores the transaction.
  * By default, rolls back only on **unchecked exceptions** (`RuntimeException` / `Error`), not checked exceptions (unless `rollbackFor = Exception.class` is set).
* **Optimistic vs. Pessimistic Locking:**
  * Optimistic (`@Version`): Checks version column at commit time (`OptimisticLockException` on conflict); great for high-read workloads.
  * Pessimistic (`@Lock(LockModeType.PESSIMISTIC_WRITE)`): Issues `SELECT ... FOR UPDATE` at the DB level; prevents concurrent edits under heavy write contention.

### Curated Reading Links
* **suhas1294 Spring Boot JPA / Hibernate Cheatsheet:** https://gist.github.com/suhas1294/b304eb21c3707ee31767ed31e1e00e83
* **rgarciacarmona JPA Cheatsheet:** https://github.com/rgarciacarmona/Java-Database-Cheatsheets/blob/master/JPA%20Cheatsheet.md
* **codingshuttle hibernate-in-one-shot-ultimate-java-orm-cheatsheet:** https://www.codingshuttle.com/blogs/hibernate-in-one-shot-ultimate-java-orm-cheatsheet-and-guide-1

---

## 4. Spring Security

### Quick Notes
* **Architecture Flow:** HTTP Request -> `DelegatingFilterProxy` -> `FilterChainProxy` -> `SecurityFilterChain` (e.g., CORS, CSRF, Authentication filters, `AuthorizationFilter`) -> Controller.
* **Authentication Components:**
  * `AuthenticationManager` (`ProviderManager`) delegates to `AuthenticationProvider`s (e.g., `DaoAuthenticationProvider`).
  * `UserDetailsService` loads user data; `PasswordEncoder` (`BCryptPasswordEncoder`) verifies hashed passwords.
* **Stateless JWT Security Setup:**
  * Disable CSRF (`csrf.disable()`) for stateless REST APIs using tokens.
  * Set `SessionCreationPolicy.STATELESS`.
  * Register a custom `OncePerRequestFilter` before `UsernamePasswordAuthenticationFilter` to validate the `Authorization: Bearer <token>` header and populate `SecurityContextHolder`.
* **Authorization:** URL-level rules via `requestMatchers(...)` in `SecurityFilterChain`, or method-level via `@EnableMethodSecurity` with `@PreAuthorize("hasRole('ADMIN')")`.

### Curated Reading Links
* **Elma-dev Spring Boot Annotations Cheat Sheet (includes Security PDF):** https://github.com/Elma-dev/Spring_Boot_Annotations_Cheat_sheet
* **MelvinKim Spring Security Configuration Cheat Sheet:** https://github.com/MelvinKim/spring-security-configuration

---

## 5. Database (SQL, MongoDB & DB Optimization)

### Quick Notes — SQL
* **ACID:** Atomicity (all-or-nothing), Consistency (valid state/constraints), Isolation (concurrent safety), Durability (WAL/redo logs survive crashes).
* **Isolation Levels (Low -> High):** Read Uncommitted -> Read Committed (Postgres default, blocks dirty reads) -> Repeatable Read (MySQL InnoDB default, blocks non-repeatable reads) -> Serializable (blocks phantom reads).
* **Logical Execution Order:** `FROM` -> `JOIN` -> `WHERE` -> `GROUP BY` -> `HAVING` -> `SELECT` -> `DISTINCT` -> `ORDER BY` -> `LIMIT`.
* **Window Functions:** `ROW_NUMBER()` (1,2,3,4), `RANK()` (1,2,2,4), `DENSE_RANK()` (1,2,2,3), `LAG()` / `LEAD()`.

### Quick Notes — MongoDB
* **Architecture:** BSON documents (max 16 MB) in collections; WiredTiger storage engine (document-level locking & compression).
* **Schema Design:** **Embed** for 1-to-1 / 1-to-few data read together; **Reference** for 1-to-many / many-to-many or large/unbounded arrays.
* **Aggregation Pipeline:** `$match` (put early to leverage indexes) -> `$group` -> `$project` -> `$lookup` -> `$unwind` -> `$sort` / `$limit`.
* **Scaling:** **Replica Set** (1 Primary + Secondaries via oplog for HA/failover); **Sharding** (horizontal scaling via Shard Key + Config Servers + `mongos` router).

### Quick Notes — Database Optimization
* **Indexing:**
  * **B-Tree:** Default for equality and range queries (`=`, `>`, `<`, `BETWEEN`, prefix `LIKE 'abc%'`).
  * **Composite Index Rules:** Follow **ESR** (Equality -> Sort -> Range) and **Leftmost Prefix Rule** (index `(A, B, C)` supports `(A)`, `(A, B)`, `(A, B, C)`—not `(B)` alone).
  * **Covering Index:** All selected columns live in the index (Index-Only Scan).
* **Query Tuning:** Use `EXPLAIN ANALYZE` (SQL) or `.explain("executionStats")` (MongoDB); avoid `SELECT *`; avoid wrapping indexed columns in functions (`WHERE YEAR(dt) = 2026` breaks index usage).
* **Pagination & Connections:** Prefer **Keyset/Cursor pagination** (`WHERE id > last_id LIMIT 20`) over deep `OFFSET`; use connection pooling (HikariCP).

### Curated Reading Links
* **xoraus Cracking The SQL Interview:** https://github.com/xoraus/CrackingTheSQLInterview
* **enochtangg Quick SQL Cheatsheet:** https://github.com/enochtangg/quick-SQL-cheatsheet
* **cheatnotes MongoDB Cheatsheet:** https://github.com/cheatnotes/mongodb-cheatsheet
* **codehariom MongoDB Interview Q&As:** https://github.com/codehariom/MongoDB-Interview-Questions-Answers

---

## 6. Docker

### Quick Notes
* **Core Concepts:** **Image** (immutable layered template) vs. **Container** (isolated process sharing host kernel via Namespaces & Cgroups).
* **Storage:** **Volumes** (Docker-managed, best for persistent DB state) vs. **Bind Mounts** (maps exact host directory path).
* **Dockerfile Best Practices:**
  * Order layers from least-frequently changed (`COPY pom.xml` + dependency download) to most-frequently changed (`COPY src`).
  * Use **Multi-Stage Builds** (compile in Maven/JDK image, copy only `.jar` into slim JRE/Distroless runtime image).
  * `ENTRYPOINT` sets the main executable; `CMD` supplies default overridable arguments.
* **Essential Commands:**
  * `docker build -t app:1.0 .`
  * `docker run -d -p 8080:8080 app:1.0`
  * `docker logs -f <container>` / `docker exec -it <container> sh`
  * `docker compose up -d --build`

### Curated Reading Links
* **kunal-gohrani Docker Interview Questions & Guide:** https://github.com/kunal-gohrani/docker-interview-questions
* **tajpouria Docker and Kubernetes Cheat Sheet:** https://github.com/tajpouria/docker-and-kubernetes-cheat-sheet

---

## 7. Kubernetes (K8s)

### Quick Notes
* **Control Plane:** `kube-apiserver` (front door), `etcd` (cluster state KV store), `kube-scheduler` (places Pods on nodes), `kube-controller-manager` (reconciliation loops).
* **Worker Node:** `kubelet` (ensures Pod containers run/stay healthy), `kube-proxy` (Service network rules), Container Runtime (`containerd`).
* **Workloads & Config:**
  * `Pod` (smallest unit) -> `Deployment` (stateless rolling updates/rollbacks) vs. `StatefulSet` (stateful apps with sticky identity & persistent storage) vs. `DaemonSet` (one Pod per node).
  * `ConfigMap` (non-sensitive config) vs. `Secret` (sensitive data).
  * **Probes:** `Liveness` (restarts hung container), `Readiness` (controls Service traffic routing), `Startup` (delays checks for slow-booting apps).
* **Networking & Scaling:** `ClusterIP` (internal), `NodePort` (node port exposure), `LoadBalancer` (cloud LB), `Ingress` (L7 HTTP/HTTPS routing + TLS), `HPA` (auto-scales Pod replicas).
* **Essential Commands:** `kubectl apply -f file.yaml`, `kubectl get pods -o wide`, `kubectl describe pod <name>`, `kubectl logs -f <name>`, `kubectl rollout undo deployment/<name>`.

### Curated Reading Links
* **sgnd Kubernetes Course & Interview Notes:** https://github.com/sgnd/kubernetes-course
* **tajpouria Docker and Kubernetes Cheat Sheet:** https://github.com/tajpouria/docker-and-kubernetes-cheat-sheet

---

## 8. AWS (Amazon Web Services)

### Quick Notes
* **Compute & Containers:** `EC2` (On-Demand, Reserved, Spot), `ALB + Auto Scaling Group` (L7 load balancing + auto-scaling), `ECS` / `EKS` (managed containers/K8s), `AWS Fargate` (serverless containers), `AWS Lambda` (event-driven serverless functions, 15-min max).
* **Storage & Databases:**
  * `S3` (object storage, 11 9s durability, lifecycle tiers), `EBS` (single-EC2 block storage), `EFS` (shared multi-AZ NFS).
  * `RDS / Aurora` (managed SQL; Multi-AZ for HA failover, Read Replicas for read scaling), `DynamoDB` (serverless NoSQL, Partition + Sort key), `ElastiCache` (managed Redis/Memcached).
* **Networking & Security:**
  * `VPC`: Public Subnets (Internet Gateway) vs. Private Subnets (NAT Gateway for outbound traffic).
  * `Security Group` (instance-level, stateful, allow-only) vs. `NACL` (subnet-level, stateless, explicit allow/deny).
  * `IAM`: Use **IAM Roles** for EC2/Lambda/ECS instead of hardcoded access keys; follow Least Privilege.
* **Messaging & Observability:** `SQS` (decoupled pull queues, Standard vs. FIFO), `SNS` (Pub/Sub push fan-out), `CloudWatch` (metrics/logs/alarms), `CloudTrail` (API audit logs).

### Curated Reading Links
* **ByteByteGo AWS Services One-Page Cheat Sheet:** https://github.com/ByteByteGoHq/system-design-101/blob/main/data/guides/aws-services-cheat-sheet.md
* **Devinterview.io 100 AWS Interview Questions:** https://github.com/Devinterview-io/aws-interview-questions
