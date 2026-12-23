# Spring Boot REST Controller Annotations & `ResponseEntity`

---

## 1. `@RestController` vs. `@Controller`
* **`@RestController` = `@Controller` + `@ResponseBody`**
* Every method inside a `@RestController` automatically serializes its return value directly into the HTTP response body (typically JSON via Jackson's `MappingJackson2HttpMessageConverter`) instead of resolving an HTML view template.

```java
@RestController
@RequestMapping("/api/v1/users") // Base URI prefix for all endpoints in this controller
public class UserController {
    // Endpoints defined here inherit "/api/v1/users"
}
```

---

## 2. Request Mapping Annotations (`@RequestMapping` & Shortcuts)

### A. `@RequestMapping` (Class & Method Level)
Maps HTTP requests to handler classes or methods based on URL path, HTTP method, headers, and media types.

```java
@RequestMapping(
    value = "/search",
    method = RequestMethod.GET,
    produces = MediaType.APPLICATION_JSON_VALUE, // Sets Content-Type response header (matches client Accept header)
    consumes = MediaType.APPLICATION_JSON_VALUE  // Restricts incoming Content-Type header
)
```

### B. HTTP Method Shortcut Annotations (Method Level Only)
Spring provides composed annotations that act as shortcuts for `@RequestMapping(method = RequestMethod.XXX)`:

| Annotation | HTTP Verb | Typical Use Case | Idempotent? | Safe (Read-only)? |
| :--- | :--- | :--- | :--- | :--- |
| **`@GetMapping`** | `GET` | Fetch a single resource or list | Yes | Yes |
| **`@PostMapping`** | `POST` | Create a new resource | No | No |
| **`@PutMapping`** | `PUT` | Full replacement of an existing resource | Yes | No |
| **`@PatchMapping`** | `PATCH` | Partial update of an existing resource | No* | No |
| **`@DeleteMapping`** | `DELETE` | Remove a resource | Yes | No |

*\*Note: Setting a field value via `PATCH` can be idempotent in practice, though the HTTP spec does not guarantee idempotency for `PATCH`.*

---

## 3. Extracting Data from Incoming Requests

### A. `@PathVariable` (URI Template Variables)
Extracts values embedded directly inside the URL path—used to **identify a specific resource**.

```java
// GET /api/v1/users/42/orders/99
@GetMapping("/{userId}/orders/{orderId}")
public ResponseEntity<OrderResponse> getOrder(
        @PathVariable Long userId,                    // Matches {userId} by name
        @PathVariable("orderId") Long id,             // Explicit mapping when parameter name differs
        @PathVariable(required = false) String tag) { // Optional path variable
    ...
}
```

### B. `@RequestParam` (Query Parameters & Form Data)
Extracts key-value pairs from the URL query string (`?key=value`) or `application/x-www-form-urlencoded` form data—used for **filtering, sorting, searching, and pagination**.

```java
// GET /api/v1/users?role=ADMIN&page=0&size=20
@GetMapping
public ResponseEntity<List<UserResponse>> listUsers(
        @RequestParam String role,                              // Required by default (missing -> 400 Bad Request)
        @RequestParam(required = false) String status,          // Optional (null if omitted)
        @RequestParam(defaultValue = "0") int page,             // Fallback value if omitted (also makes it optional)
        @RequestParam(name = "size", defaultValue = "10") int pageSize) {
    ...
}
```

### `@PathVariable` vs. `@RequestParam` (Interview Comparison)
| Dimension | `@PathVariable` | `@RequestParam` |
| :--- | :--- | :--- |
| **Where in URL?** | Inside the URI path (`/users/42`) | After `?` in query string (`/users?id=42`) |
| **Primary Purpose** | Identifying a specific resource | Filtering, sorting, searching, pagination |
| **Default `required`** | `true` | `true` |
| **Supports `defaultValue`?** | **No** | **Yes** (`defaultValue = "10"`) |
| **Missing Value Error** | `404 Not Found` (route mismatch) or `MissingPathVariableException` | `400 Bad Request` (`MissingServletRequestParameterException`) |

---

### C. `@RequestBody` (JSON / XML Payload Deserialization)
Reads the raw HTTP request body and uses an **`HttpMessageConverter`** (Jackson) to deserialize JSON into a Java DTO.
* Combine with **`@Valid`** (or `@Validated`) to trigger Jakarta Bean Validation (`@NotBlank`, `@Email`, `@Min`, etc.).

```java
@PostMapping
public ResponseEntity<UserResponse> createUser(@Valid @RequestBody CreateUserRequest request) {
    ...
}
```

### D. `@RequestHeader` & `@CookieValue`
Extracts HTTP headers or browser cookies directly into method parameters.

```java
@GetMapping("/profile")
public ResponseEntity<UserResponse> getProfile(
        @RequestHeader("Authorization") String authHeader,
        @RequestHeader(value = "X-Correlation-Id", required = false) String correlationId,
        @CookieValue(value = "SESSION_ID", required = false) String sessionId) {
    ...
}
```

### E. `@ModelAttribute` (Multipart File Uploads & Query/Form Binding)
Binds multiple query parameters or `multipart/form-data` fields onto a single Java object (commonly used when uploading files alongside metadata).

```java
@PostMapping(value = "/avatar", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
public ResponseEntity<String> uploadAvatar(
        @RequestParam("file") MultipartFile file,
        @ModelAttribute UserMetadataForm metadata) {
    ...
}
```

---

## 4. `ResponseEntity<T>` — Full Control Over the HTTP Response

### Why Use `ResponseEntity<T>` Instead of Returning a Raw DTO?
Returning a plain DTO (`UserResponse`) always sends `200 OK` with default headers. **`ResponseEntity<T>`** wraps your response body and gives full control over:
1. **HTTP Status Code** (`200 OK`, `201 Created`, `204 No Content`, `400 Bad Request`, `404 Not Found`, etc.)
2. **Response Headers** (`Location`, `ETag`, `Cache-Control`, custom `X-*` headers)
3. **Response Body** (strongly typed generic `<T>`, or `Void` when no body is returned)

### Common `ResponseEntity` Patterns in Production
```java
@RestController
@RequestMapping("/api/v1/users")
@RequiredArgsConstructor
public class UserController {

    private final UserService userService;

    // 1. 200 OK with body + custom header
    @GetMapping("/{id}")
    public ResponseEntity<UserResponse> getUser(@PathVariable Long id) {
        UserResponse user = userService.findById(id);
        return ResponseEntity.ok()
                .header("X-App-Version", "1.0")
                .body(user);
    }

    // 2. 201 Created + standard 'Location' URI header (REST best practice for POST)
    @PostMapping
    public ResponseEntity<UserResponse> createUser(@Valid @RequestBody CreateUserRequest req) {
        UserResponse created = userService.create(req);

        URI location = ServletUriComponentsBuilder
                .fromCurrentRequest()
                .path("/{id}")
                .buildAndExpand(created.getId())
                .toUri();

        return ResponseEntity.created(location).body(created);
    }

    // 3. 204 No Content (REST best practice for DELETE or bodyless PUT/PATCH)
    @DeleteMapping("/{id}")
    public ResponseEntity<Void> deleteUser(@PathVariable Long id) {
        userService.delete(id);
        return ResponseEntity.noContent().build();
    }

    // 4. Conditional response (200 OK vs 404 Not Found)
    @GetMapping("/by-email")
    public ResponseEntity<UserResponse> findByEmail(@RequestParam String email) {
        return userService.findOptionalByEmail(email)
                .map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.notFound().build());
    }
}
```

### `@ResponseStatus` vs. `ResponseEntity<T>`
* **`@ResponseStatus(HttpStatus.CREATED)`:** Declarative annotation placed on a controller method (or custom exception class) to set a static status code.
* **`ResponseEntity<T>`:** Programmatic builder—preferred in production because it lets you return **dynamic status codes** depending on runtime logic and attach **custom HTTP headers** (like `Location`).

---

## 5. Global Exception Handling (`@RestControllerAdvice` + `@ExceptionHandler`)
Never wrap every controller method in `try-catch` blocks. Centralize error responses using **`@RestControllerAdvice`** (`@ControllerAdvice` + `@ResponseBody`) and Spring Boot 3's standard RFC 7807 **`ProblemDetail`** (or a custom `ErrorResponse` DTO).

```java
@RestControllerAdvice
public class GlobalExceptionHandler {

    // 1. Handle Resource Not Found -> 404
    @ExceptionHandler(ResourceNotFoundException.class)
    public ResponseEntity<ProblemDetail> handleNotFound(ResourceNotFoundException ex) {
        ProblemDetail problem = ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, ex.getMessage());
        problem.setTitle("Resource Not Found");
        return ResponseEntity.status(HttpStatus.NOT_FOUND).body(problem);
    }

    // 2. Handle @Valid DTO Validation Errors -> 400
    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<Map<String, String>> handleValidationErrors(MethodArgumentNotValidException ex) {
        Map<String, String> errors = new HashMap<>();
        ex.getBindingResult().getFieldErrors()
                .forEach(err -> errors.put(err.getField(), err.getDefaultMessage()));
        return ResponseEntity.badRequest().body(errors);
    }
}
```

---

## 6. Quick SDE-2 Interview Gotchas
1. **`consumes` vs. `produces` in `@RequestMapping`:**
   * `consumes` checks the incoming **`Content-Type`** header (returns `415 Unsupported Media Type` if mismatched).
   * `produces` checks the incoming **`Accept`** header (returns `406 Not Acceptable` if mismatched) and sets the response `Content-Type`.
2. **Multiple `@RequestBody` parameters in one method:**
   * **Not allowed.** An HTTP request has only one body stream; once read by Jackson, it cannot be read again. Combine multiple objects into a single wrapper DTO.
3. **Why `@RequestParam` fails on missing `int` without `defaultValue`:**
   * If `required = false` is set on a primitive `int page` without `defaultValue`, Spring tries to inject `null` into a primitive `int` and throws `IllegalStateException`. Always use wrapper types (`Integer`) or specify `defaultValue`.
4. **Java Parameter Name Resolution (`-parameters` compiler flag):**
   * Writing `@PathVariable Long id` without specifying `"id"` relies on compiling with `-parameters` (enabled automatically by `spring-boot-starter-parent`). Without it, Spring throws `IllegalArgumentException: Name for argument of type [java.lang.Long] not specified`.
