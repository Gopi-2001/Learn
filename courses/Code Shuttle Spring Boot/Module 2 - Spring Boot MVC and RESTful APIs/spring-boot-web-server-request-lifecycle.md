# Spring Boot Web Server & Request Lifecycle

## 1. Embedded Web Server Architecture in Spring Boot
In traditional Java web apps, you built a `.war` file and deployed it into a standalone external server (Tomcat/JBoss). **Spring Boot flips this model**: it embeds the web server (Tomcat by default, or Jetty/Undertow) inside your executable JAR and starts it programmatically during `SpringApplication.run()`.

### How Tomcat Starts Under the Hood
1. `SpringApplication.run()` creates a `ServletWebServerApplicationContext` (for Spring MVC apps).
2. During `onRefresh()`, `TomcatServletWebServerFactory` creates an embedded `Tomcat` instance, configures the port (`server.port`, default `8080`), connector (`Http11NioProtocol`), and thread pool.
3. Spring Boot registers its central servlet—**`DispatcherServlet`**—into the embedded Servlet Container (`ServletContext`) mapped to `/` (all incoming requests).
4. Once all beans are initialized, the Tomcat Connector binds to the TCP socket and begins accepting HTTP connections.

---

## 2. Why Do We Need a Servlet Container & Servlets?
A raw JVM only understands TCP/IP sockets (`java.net.Socket`) and byte streams—it does **not** natively parse HTTP/1.1 or HTTP/2 protocols, headers, cookies, sessions, or TLS.

* **Role of the Servlet Container (Tomcat):**
  1. Listens on a TCP port (e.g., `8080`) using non-blocking I/O (**NIO**) acceptor/poller threads.
  2. Parses raw incoming HTTP bytes into standardized Java objects: **`HttpServletRequest`** and **`HttpServletResponse`**.
  3. Manages a **Worker Thread Pool** (`server.tomcat.threads.max`, default `200`) to process requests concurrently.
  4. Manages the lifecycle of `Filter`s and `Servlet`s.
* **Why `DispatcherServlet` Exists (Front Controller Pattern):**
  * Without a Front Controller, you would have to write dozens of low-level `HttpServlet` subclasses, manually parse URLs/JSON, and wire them in `web.xml`.
  * **`DispatcherServlet` extends `HttpServlet`** and acts as the single entry point (**Front Controller**) that bridges the standard Jakarta Servlet API (`jakarta.servlet.http.HttpServlet`) with the Spring IoC container and Spring MVC ecosystem.

### Deep Dive: What Does "A Raw JVM Only Understands TCP/IP Sockets" Mean?
Out of the box, standard Java (`java.net.ServerSocket` / `Socket`) can open a network port and send/receive **raw byte streams (`0`s and `1`s)** over TCP/IP, but it has **no built-in understanding of the HTTP protocol** (methods like `GET`/`POST`, URLs, headers, cookies, query params, TLS, or sessions).

* **What actually hits the JVM on port `8080`:**
  An unstructured stream of raw bytes representing plain text:
  ```text
  GET /orders/42 HTTP/1.1\r\n
  Host: localhost:8080\r\n
  Authorization: Bearer xyz\r\n\r\n
  ```
* **Without a Servlet Container (Raw Java):** You would have to manually read byte streams until `\r\n\r\n`, split strings to extract the HTTP method and path, parse headers/cookies, manage keep-alive connections and thread pools, and format valid `"HTTP/1.1 200 OK\r\n..."` response bytes yourself.
* **How Tomcat Bridges the Gap:**
  ```text
  Raw TCP Bytes ──► [ Raw JVM Socket ] ──► [ Tomcat (HTTP Parser) ] ──► HttpServletRequest ──► DispatcherServlet
  ```
  * **Raw JVM (`Socket`):** Like a **telephone line**—carries raw byte signals without understanding the language.
  * **Tomcat (Servlet Container):** Like a **translator**—parses raw HTTP bytes according to the HTTP/1.1 or HTTP/2 spec and wraps them into structured `HttpServletRequest` and `HttpServletResponse` Java objects for Spring Boot.

---

## 3. End-to-End Request Lifecycle (Step-by-Step)

```text
[Client HTTP Request]
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│ 1. Embedded Tomcat (Connector + NIO Poller)               │
│    - Accepts TCP connection, parses HTTP bytes            │
│    - Creates HttpServletRequest & HttpServletResponse     │
│    - Assigns a Worker Thread from Tomcat Thread Pool      │
└───────────────────────────┬───────────────────────────────┘
                            │
                            ▼
┌───────────────────────────────────────────────────────────┐
│ 2. Servlet Filter Chain (ApplicationFilterChain)          │
│    - Spring Security FilterChainProxy (AuthN/AuthZ)       │
│    - CORS Filter, Logging/MDC Filter, Encoding Filter     │
│    - Calls filterChain.doFilter(req, res)                 │
└───────────────────────────┬───────────────────────────────┘
                            │
                            ▼
┌───────────────────────────────────────────────────────────┐
│ 3. DispatcherServlet.doDispatch(request, response)        │
│    - Central Spring MVC Front Controller                  │
└──────┬────────────────────┬────────────────────┬──────────┘
       │                    │                    │
       ▼ (Step 4)           ▼ (Step 5)           ▼ (Step 6)
┌──────────────┐   ┌─────────────────┐   ┌──────────────────┐
│ Handler      │   │ Handler         │   │ Handler          │
│ Mapping      │   │ Interceptor     │   │ Adapter          │
│ (Finds route │   │ (preHandle)     │   │ (Invokes method, │
│  & Handler)  │   │                 │   │  resolves args & │
└──────────────┘   └─────────────────┘   │  HttpMessageConv)│
                                         └────────┬─────────┘
                                                  │
                                                  ▼ (Step 7)
                                         ┌──────────────────┐
                                         │ @RestController  │
                                         │ / @Controller    │
                                         │ (Business Logic) │
                                         └────────┬─────────┘
                                                  │
       ┌──────────────────────────────────────────┘
       ▼ (Step 8: Return Value Handling)
  - REST (@ResponseBody): HttpMessageConverter (Jackson) writes JSON directly to HttpServletResponse
  - MVC (View name): ViewResolver resolves template (Thymeleaf/JSP) & renders HTML
       │
       ▼ (Step 9)
  - HandlerInterceptor.postHandle() -> ExceptionResolver (if thrown) -> afterCompletion()
       │
       ▼ (Step 10)
  - Unwinds Servlet Filters -> Tomcat flushes HTTP response -> Worker thread returns to pool
```

### Detailed Breakdown of Each Component

1. **Tomcat Acceptor & Worker Thread Assignment:**
   * Tomcat's NIO Acceptor accepts the socket; Poller detects readable bytes and hands the task to a Worker Thread (`http-nio-8080-exec-1`).
   * *Important:* Tomcat uses a **Thread-per-Request** model (1 worker thread stays bound for the duration of the synchronous request, unless Async Servlet or Java 21 Virtual Threads `spring.threads.virtual.enabled=true` are enabled).
2. **Servlet Filter Chain (`jakarta.servlet.Filter`):**
   * Executes **before** `DispatcherServlet`. Filters operate on raw `ServletRequest` and `ServletResponse` and know nothing about Spring controllers.
   * Examples: `DelegatingFilterProxy` / `FilterChainProxy` (Spring Security), `OncePerRequestFilter`, `CharacterEncodingFilter`, `CorsFilter`.
3. **`DispatcherServlet` (`doService()` -> `doDispatch()`):**
   * Initializes request-scoped attributes (`WebApplicationContext`, `LocaleResolver`, `ThemeResolver`) and delegates to `doDispatch()`.
4. **`HandlerMapping` (Route Discovery):**
   * `DispatcherServlet` iterates through registered `HandlerMapping` beans (primarily **`RequestMappingHandlerMapping`**) to find which controller method matches the HTTP method (`GET`/`POST`), URL path, headers, and `consumes`/`produces` media types.
   * Returns a **`HandlerExecutionChain`** containing:
     * The target **Handler** (typically a `HandlerMethod` wrapping your controller bean + `Method` object).
     * All matching **`HandlerInterceptor`** instances for that URL pattern.
   * *If no route matches:* Throws `NoHandlerFoundException` / `NoResourceFoundException` (returns `404 Not Found`).
5. **Why Do We Need `HandlerAdapter`? (Adapter Design Pattern):**
   * **Interview Gold:** `DispatcherServlet` does not call your controller directly because Spring MVC supports *multiple* styles of handlers:
     * Annotated `@Controller` / `@RestController` methods (`RequestMappingHandlerAdapter`)
     * Classic `Controller` interface implementations (`SimpleControllerHandlerAdapter`)
     * Low-level `HttpRequestHandler` beans (`HttpRequestHandlerAdapter`, used for static resources)
     * Functional endpoints (`RouterFunction` / `HandlerFunctionAdapter`)
   * **`HandlerAdapter` decouples `DispatcherServlet` from how a handler is invoked.** `DispatcherServlet` simply asks each adapter `supports(handler)` and calls `adapter.handle(request, response, handler)`.
6. **`HandlerInterceptor.preHandle()`:**
   * Runs *after* route matching (so it has access to the `HandlerMethod` and annotations) and *before* the controller method executes. Returning `false` short-circuits the request.
7. **Argument Resolution, Data Binding & `HttpMessageConverter` (Inside `RequestMappingHandlerAdapter`):**
   * Before invoking your Java method, `RequestMappingHandlerAdapter` uses **`HandlerMethodArgumentResolver`** implementations to populate every method parameter:
     * `@PathVariable` -> `PathVariableMethodArgumentResolver`
     * `@RequestParam` -> `RequestParamMethodArgumentResolver`
     * `@RequestHeader` -> `RequestHeaderMethodArgumentResolver`
     * `@RequestBody` -> `RequestResponseBodyMethodProcessor` invokes **`HttpMessageConverter`** (e.g., `MappingJackson2HttpMessageConverter`) to deserialize JSON into a Java DTO, then triggers **`@Valid` / Bean Validation** (throwing `MethodArgumentNotValidException` on failure).
8. **Controller Execution & Return Value Handling:**
   * Reflection invokes your `@RestController` method.
   * **`HandlerMethodReturnValueHandler`** processes the return value:
     * **For REST (`@RestController` = `@Controller` + `@ResponseBody`):** `RequestResponseBodyMethodProcessor` uses `HttpMessageConverter` (Jackson) to serialize the returned Java object / `ResponseEntity` straight into the `HttpServletResponse` output stream. **`ViewResolver` is completely skipped.**
     * **For Server-Side MVC (`@Controller` returning a `String` view name):** `DispatcherServlet` passes the logical view name to **`ViewResolver`** (e.g., `ThymeleafViewResolver`), which locates the template and renders HTML into `HttpServletResponse`.
9. **Exception Handling (`HandlerExceptionResolver`):**
   * If an exception is thrown anywhere in steps 4–8, `DispatcherServlet` catches it and passes it to `HandlerExceptionResolver` beans—most notably **`ExceptionHandlerExceptionResolver`**, which matches `@ExceptionHandler` methods inside `@ControllerAdvice` / `@RestControllerAdvice` classes.
10. **`afterCompletion()` & Response Flush:**
    * `HandlerInterceptor.afterCompletion()` runs (guaranteed cleanup, even if an exception occurred).
    * Control unwinds back through the Servlet Filter chain, Tomcat writes the HTTP status, headers, and body over the socket, and the worker thread is returned to the pool.

---

## 4. Key Component Comparison Tables (Common Interview Questions)

### A. Servlet `Filter` vs. Spring `HandlerInterceptor` vs. Spring AOP
| Dimension | Servlet `Filter` | Spring `HandlerInterceptor` | Spring AOP (`@Aspect`) |
| :--- | :--- | :--- | :--- |
| **Specification** | Jakarta Servlet API (`jakarta.servlet`) | Spring MVC (`org.springframework.web.servlet`) | Spring AOP / AspectJ |
| **Execution Order** | **1st** (Outside `DispatcherServlet`) | **2nd** (Inside `DispatcherServlet`, before/after Handler) | **3rd** (Wraps the Controller/Service bean proxy) |
| **Knows Target Controller?** | No (only sees raw URL & headers) | Yes (receives `Object handler` / `HandlerMethod`) | Yes (has `JoinPoint`, method args, return value) |
| **Can Modify `Request`/`Response` Streams?** | Yes (via `HttpServletRequestWrapper` / `ResponseWrapper`) | No (cannot easily replace input/output streams) | No (operates on Java method args & return objects) |
| **Best Use Cases** | Security (`FilterChainProxy`), CORS, rate limiting, request body logging, encoding | Auth checks per route, request timing/metrics, adding common model attributes | Method-level auditing, `@Transactional`, caching, retries |

### B. `@Controller` vs. `@RestController`
| Feature | `@Controller` | `@RestController` |
| :--- | :--- | :--- |
| **Annotation Definition** | `@Component` specialization | `@Controller` + `@ResponseBody` |
| **Return Value Handling** | Treated as a **View Name** -> passed to `ViewResolver` | Serialized directly to HTTP response body via `HttpMessageConverter` |
| **To Return JSON** | Must add `@ResponseBody` on the method or return `ResponseEntity` | Default behavior for all methods |

---

## 5. High-Yield SDE-2 Interview Q&As (Tricky & Deep Questions)

### Q1: Why not just use `DispatcherServlet` directly without `HandlerAdapter`?
**Answer:** Because `DispatcherServlet` is designed around the **Open/Closed Principle** and the **Adapter Pattern**. Spring MVC supports multiple handler programming models (`@RequestMapping` annotations, `HttpRequestHandler` for static files, functional `RouterFunction`s, and legacy `Controller` interfaces). Instead of hardcoding `if/else` reflection logic inside `DispatcherServlet`, `HandlerAdapter` abstracts execution behind a single `handle()` interface—allowing new handler styles to be plugged in without modifying `DispatcherServlet`.

### Q2: If an exception is thrown inside a `Filter` vs. inside a `@RestController`, will `@RestControllerAdvice` catch both?
**Answer:**
* **Exception in `@RestController` / `@Service` / `HandlerInterceptor`:** **Yes**, `@RestControllerAdvice` (`ExceptionHandlerExceptionResolver`) catches it because it executes *inside* `DispatcherServlet.doDispatch()`.
* **Exception in a Servlet `Filter` (e.g., Spring Security JWT filter):** **No**, `@RestControllerAdvice` will **NOT** catch it because Filters execute *outside* `DispatcherServlet`. To handle filter exceptions cleanly, you must either register an `AuthenticationEntryPoint` / `AccessDeniedHandler` (in Spring Security) or inject `HandlerExceptionResolver` into the filter and delegate via `resolver.resolveException(request, response, null, ex)`.

### Q3: What happens if a request arrives when all 200 Tomcat worker threads are busy?
**Answer:**
1. Incoming TCP connections wait in Tomcat's OS/socket **`acceptCount` queue** (default `100` via `server.tomcat.accept-count`).
2. Once both the worker pool (`200`) and the accept queue (`100`) are full, the OS kernel refuses or drops new TCP connections (clients see connection refused or timeout).
3. *Fix for I/O-bound bottlenecks:* Optimize slow downstream DB/HTTP calls, tune `server.tomcat.threads.max` & `accept-count`, use reactive WebFlux (Netty event loop), or enable **Java 21 Virtual Threads** (`spring.threads.virtual.enabled=true`), which replaces the fixed platform thread pool with lightweight virtual threads per request.

### Q4: How does `DispatcherServlet` handle `ThreadLocal` variables (like SecurityContext or MDC)?
**Answer:** Because Tomcat reuses worker threads from a pool across different users' requests, any `ThreadLocal` data left behind would cause **data leaks across requests**.
* Spring Security's `SecurityContextHolderFilter` clears `SecurityContextHolder` in a `finally` block as the filter chain unwinds.
* `DispatcherServlet` resets `LocaleContextHolder` and `RequestContextHolder` in `resetContextHolders()` after `doDispatch()` completes.
* Always clear custom `ThreadLocal` / SLF4J `MDC` values in a `Filter`'s `finally` block.

### Q5: How does Spring Boot decide whether to start Tomcat (Servlet) vs. Netty (Reactive)?
**Answer:** Based on classpath dependencies inside `SpringApplication.deduceWebApplicationType()`:
* If `spring-webmvc` is on the classpath -> `WebApplicationType.SERVLET` -> starts Tomcat + `DispatcherServlet`.
* If `spring-webflux` is on the classpath (and `spring-webmvc` is absent) -> `WebApplicationType.REACTIVE` -> starts Netty + `DispatcherHandler`.
* If both are present -> **`SERVLET` wins** by default.

### Q6: What is the difference between `/*` and `/` servlet URL mappings in `DispatcherServlet`?
**Answer:**
* **`/` (Default Servlet mapping, used by Spring Boot):** Matches all requests that don't match a more specific servlet, **excluding** `.jsp` files (allowing a JSP servlet to render views without infinite recursion).
* **`/*` (Path mapping):** Matches *everything*, including `.jsp` forwards—which would cause `DispatcherServlet` to intercept its own JSP view dispatch in an infinite loop.
