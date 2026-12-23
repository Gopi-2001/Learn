# HTTP PUT vs. PATCH & Java Reflection

---

# Part 1: Full Update (`PUT`) vs. Partial Update (`PATCH`) in Spring Boot

## 1. Core Conceptual Difference
| Feature | `PUT` (Full Replacement) | `PATCH` (Partial Modification) |
| :--- | :--- | :--- |
| **Semantics** | Replaces the **entire** target resource with the request payload. | Applies **partial** changes only to the fields sent in the request. |
| **Payload Requirement** | Client sends **all** fields (missing fields overwrite existing values as `null` or fail validation). | Client sends **only the fields to change** (omitted fields stay untouched). |
| **Idempotency** | **Strictly Idempotent** — calling `PUT` 5 times with the same body produces the exact same state. | **Not guaranteed idempotent** (e.g., `{"incrementViews": 1}` changes state on each call, though setting fields like `{"status": "ACTIVE"}` is idempotent). |
| **Validation** | Uses `@Valid` with strict `@NotNull` / `@NotBlank` rules on required resource fields. | Fields are optional (`null` = "do not update"); validate only non-null values if present. |
| **HTTP Status** | `200 OK` (with updated body) or `204 No Content`. | `200 OK` (with updated body) or `204 No Content`. |

---

## 2. Spring Boot Implementation Example (`PUT` vs. `PATCH`)

### A. Entity & DTOs
```java
@Entity
@Table(name = "products")
@Getter @Setter
@NoArgsConstructor @AllArgsConstructor
public class Product {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String name;
    private String description;
    private Double price;
    private Integer stock;
}

// PUT Request DTO: All mandatory fields required for full replacement
@Getter @Setter
public class UpdateProductPutRequest {
    @NotBlank(message = "Name is required")
    private String name;

    private String description; // Explicitly overwritten even if null

    @NotNull(message = "Price is required")
    @Positive
    private Double price;

    @NotNull(message = "Stock is required")
    @Min(0)
    private Integer stock;
}

// PATCH Request DTO: Every field is optional (wrapper types so omitted = null)
@Getter @Setter
public class PatchProductRequest {
    private String name;
    private String description;

    @Positive(message = "Price must be positive if provided")
    private Double price;

    @Min(value = 0, message = "Stock cannot be negative")
    private Integer stock;
}
```

### B. REST Controller (`@PutMapping` & `@PatchMapping`)
```java
@RestController
@RequestMapping("/api/products")
@RequiredArgsConstructor
public class ProductController {

    private final ProductService productService;

    // FULL UPDATE (PUT)
    @PutMapping("/{id}")
    public ResponseEntity<Product> replaceProduct(
            @PathVariable Long id,
            @Valid @RequestBody UpdateProductPutRequest request) {
        return ResponseEntity.ok(productService.replaceProduct(id, request));
    }

    // PARTIAL UPDATE (PATCH)
    @PatchMapping("/{id}")
    public ResponseEntity<Product> patchProduct(
            @PathVariable Long id,
            @Valid @RequestBody PatchProductRequest request) {
        return ResponseEntity.ok(productService.patchProduct(id, request));
    }
}
```

### C. Service Layer Approaches for `PATCH`
```java
@Service
@RequiredArgsConstructor
public class ProductService {

    private final ProductRepository productRepository;

    // 1. PUT: Overwrites every field on the entity
    @Transactional
    public Product replaceProduct(Long id, UpdateProductPutRequest req) {
        Product product = productRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("Product not found: " + id));

        product.setName(req.getName());
        product.setDescription(req.getDescription()); // Sets null if omitted!
        product.setPrice(req.getPrice());
        product.setStock(req.getStock());

        return productRepository.save(product);
    }

    // 2. PATCH (Approach A — Explicit Null Checks: Safest & Most Readable)
    @Transactional
    public Product patchProduct(Long id, PatchProductRequest req) {
        Product product = productRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("Product not found: " + id));

        if (req.getName() != null) {
            product.setName(req.getName());
        }
        if (req.getDescription() != null) {
            product.setDescription(req.getDescription());
        }
        if (req.getPrice() != null) {
            product.setPrice(req.getPrice());
        }
        if (req.getStock() != null) {
            product.setStock(req.getStock());
        }

        return productRepository.save(product);
    }
}
```

### D. Dynamic `PATCH` Using `BeanUtils.copyProperties` or Reflection
When a DTO has 20+ fields, writing repetitive `if (field != null)` checks gets verbose. You can copy only non-null properties dynamically:

```java
// Approach B — Using Spring's BeanUtils + Reflection helper
@Transactional
public Product patchProductDynamic(Long id, PatchProductRequest req) {
    Product existing = productRepository.findById(id)
            .orElseThrow(() -> new RuntimeException("Product not found: " + id));

    // Copies all non-null properties from 'req' to 'existing'
    BeanUtils.copyProperties(req, existing, getNullPropertyNames(req));

    return productRepository.save(existing);
}

private String[] getNullPropertyNames(Object source) {
    final BeanWrapper src = new BeanWrapperImpl(source);
    return Arrays.stream(src.getPropertyDescriptors())
            .map(FeatureDescriptor::getName)
            .filter(name -> src.getPropertyValue(name) == null)
            .toArray(String[]::new);
}
```

### E. SDE-2 Interview Gotcha: "Omitted Field" vs. "Explicit `null`" in `PATCH`
In standard Java DTOs, both `{ "price": 500 }` (description omitted) and `{ "price": 500, "description": null }` (user wants to clear description) deserialize `description` as `null`.
* **How to solve it in production:**
  1. **JSON Merge Patch (`application/merge-patch+json` — RFC 7396):** Use Jackson's `JsonNode` (check `node.has("description")` vs `node.get("description").isNull()`) or `JsonNullable<T>` (`org.openapitools:jackson-databind-nullable`) to distinguish `undefined` (`!isPresent()`) from explicit `null` (`isPresent() && get() == null`).
  2. **JSON Patch (`application/json-patch+json` — RFC 6902):** Accepts an array of operations:
     ```json
     [
       { "op": "replace", "path": "/price", "value": 499.99 },
       { "op": "remove", "path": "/description" }
     ]
     ```

---
---

# Part 2: Java Reflection — Basics, Examples & Real-World Uses

## 1. What is Java Reflection?
**Java Reflection** (`java.lang.reflect`) is an API that allows a running Java program to **inspect and manipulate classes, interfaces, fields, methods, and constructors at runtime**—even if their names are unknown at compile time or they are marked `private`.

* **Core Entry Point (`Class<?>`):** Every loaded type in the JVM has an associated `java.lang.Class` object representing its metadata.

---

## 2. Three Ways to Obtain a `Class<?>` Object
```java
// 1. Class literal (.class) — fastest, compile-time safe
Class<Product> clazz1 = Product.class;

// 2. From an existing object instance (.getClass())
Product p = new Product();
Class<?> clazz2 = p.getClass();

// 3. Dynamically by fully qualified class name (Class.forName)
Class<?> clazz3 = Class.forName("com.example.app.entity.Product");
```

---

## 3. Core Reflection Operations (Code Examples)

```java
import java.lang.reflect.*;

public class ReflectionDemo {
    public static void main(String[] args) throws Exception {
        Class<?> clazz = Class.forName("com.example.app.entity.Product");

        // 1. Instantiate an object dynamically using its no-arg constructor
        Constructor<?> constructor = clazz.getDeclaredConstructor();
        Object productInstance = constructor.newInstance();

        // 2. Inspect & modify a PRIVATE field
        Field nameField = clazz.getDeclaredField("name");
        nameField.setAccessible(true); // Bypasses Java 'private' access check
        nameField.set(productInstance, "Mechanical Keyboard");
        System.out.println("Read private field: " + nameField.get(productInstance));

        // 3. Inspect & invoke a method dynamically
        Method setPriceMethod = clazz.getMethod("setPrice", Double.class);
        setPriceMethod.invoke(productInstance, 129.99);

        // 4. Inspect annotations on class, fields, or methods
        if (clazz.isAnnotationPresent(jakarta.persistence.Entity.class)) {
            System.out.println(clazz.getSimpleName() + " is a JPA Entity!");
        }
    }
}
```

### `getFields()` vs. `getDeclaredFields()` (Common Exam/Interview Trap)
| Method | Visibility Returned | Includes Inherited (Superclass) Members? |
| :--- | :--- | :--- |
| `getFields()` / `getMethods()` | **`public` only** | **Yes** (walks up superclass hierarchy) |
| `getDeclaredFields()` / `getDeclaredMethods()` | **All (`public`, `protected`, package, `private`)** | **No** (only members declared directly in that class) |

---

## 4. Practical Example: Building a Generic `PATCH` Updater Using Pure Reflection
Here is how reflection powers dynamic partial updates by copying non-null fields from a `patchDto` to a `targetEntity`:

```java
import java.lang.reflect.Field;

public class ReflectionPatcher {

    public static <S, T> void copyNonNullFields(S source, T target) {
        Field[] sourceFields = source.getClass().getDeclaredFields();

        for (Field srcField : sourceFields) {
            try {
                srcField.setAccessible(true);
                Object value = srcField.get(source);

                // Only copy if the client provided a non-null value
                if (value != null) {
                    Field targetField = findField(target.getClass(), srcField.getName());
                    if (targetField != null && targetField.getType().isAssignableFrom(srcField.getType())) {
                        targetField.setAccessible(true);
                        targetField.set(target, value);
                    }
                }
            } catch (IllegalAccessException e) {
                throw new RuntimeException("Failed to patch field: " + srcField.getName(), e);
            }
        }
    }

    private static Field findField(Class<?> clazz, String fieldName) {
        Class<?> current = clazz;
        while (current != null && current != Object.class) {
            try {
                return current.getDeclaredField(fieldName);
            } catch (NoSuchFieldException ignored) {
                current = current.getSuperclass(); // Check parent classes too
            }
        }
        return null;
    }
}
```

---

## 5. Where Reflection is Used in Real-World Java & Spring Boot
Almost every major Java framework relies heavily on reflection under the hood:

1. **Spring IoC & Dependency Injection:** Scans `@Component` classes, reads `@Autowired` fields/constructors via reflection, calls `Constructor.newInstance()`, and injects dependencies.
2. **Spring MVC (`DispatcherServlet` & `RequestMappingHandlerAdapter`):** Scans `@GetMapping`/`@PostMapping` methods and invokes your controller method via `Method.invoke(controllerBean, resolvedArgs)`.
3. **Jackson (JSON Serialization/Deserialization):** Inspects DTO fields/getters/setters to convert JSON strings into Java objects and vice versa.
4. **Hibernate / JPA:** Instantiates `@Entity` objects using their no-arg constructor and maps database columns to private fields.
5. **Object Mappers (ModelMapper / BeanUtils):** Dynamically reads source properties and writes matching destination properties.
6. **JUnit 5 & Mockito:** Discovers `@Test` methods and injects `@Mock` dependencies into private fields (`@InjectMocks`).

---

## 6. Drawbacks & SDE-2 Best Practices for Reflection
1. **Performance Overhead:** Reflection bypasses certain JIT compiler optimizations and requires runtime metadata lookups. *(Mitigation: Cache `Field` and `Method` objects in a `ConcurrentHashMap` rather than calling `getDeclaredField()` inside hot loops.)*
2. **Loss of Compile-Time Type Safety:** Typos in field/method names fail at runtime (`NoSuchFieldException`, `IllegalArgumentException`) instead of at compile time.
3. **Breaks Encapsulation:** `setAccessible(true)` mutates `private` state directly, bypassing validation or invariants inside setter methods.
4. **Java 9+ Module System Restrictions (`InaccessibleObjectException`):** Calling `setAccessible(true)` on internal JDK classes (`java.base`) fails in Java 17/21 unless explicitly opened via `--add-opens`.
