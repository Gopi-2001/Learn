# ModelMapper in Spring Boot — Complete Guide & Best Practices

## 1. What is ModelMapper & Why Use It?
**ModelMapper** is an intelligent object-mapping library in Java that automatically maps fields from one object to another (most commonly between **JPA Entities** and **DTOs** — Data Transfer Objects).

### Why Not Expose Entities Directly in REST APIs?
1. **Security:** Entities often contain sensitive fields (`passwordHash`, `internalRole`, `createdBy`) that shouldn't leak in JSON responses.
2. **Decoupling:** Changing a database column/field name shouldn't automatically break your public API contract.
3. **Avoids Infinite Recursion (`StackOverflowError`):** Bidirectional JPA relationships (`User` <-> `Order`) crash Jackson JSON serialization when entities are returned directly.
4. **Eliminates Boilerplate:** Replaces repetitive manual `dto.setFirstName(entity.getFirstName())` code.

---

## 2. Setup in Spring Boot (Maven)

Add the `modelmapper` dependency to your `pom.xml`:

```xml
<dependency>
    <groupId>org.modelmapper</groupId>
    <artifactId>modelmapper</artifactId>
    <version>3.2.1</version>
</dependency>
```

---

## 3. Spring Configuration (`@Configuration` + `@Bean`)
**Rule:** Never instantiate `new ModelMapper()` inside every method call—it caches type maps and reflection metadata internally, so **register it as a singleton `@Bean`**.

```java
package com.example.app.config;

import org.modelmapper.ModelMapper;
import org.modelmapper.convention.MatchingStrategies;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class ModelMapperConfig {

    @Bean
    public ModelMapper modelMapper() {
        ModelMapper modelMapper = new ModelMapper();

        // Recommended: STRICT strategy avoids accidental wrong mappings when field names partially overlap
        modelMapper.getConfiguration()
                .setMatchingStrategy(MatchingStrategies.STRICT)
                .setSkipNullEnabled(true); // Useful for partial updates (PATCH/PUT)

        return modelMapper;
    }
}
```

### Matching Strategies Explained
| Strategy | Behavior | When to Use |
| :--- | :--- | :--- |
| **`STANDARD`** *(Default)* | Tokenizes field names; destination words must match source tokens in any order. | Simple flat objects, though prone to accidental matches on large classes. |
| **`STRICT`** *(Recommended)* | Source and destination property names must match **100% identically**. | **Production Spring Boot apps**—prevents silent bugs from partial name collisions. |
| **`LOOSE`** | Matches last property name token in hierarchies (`address.city` -> `city`). | Flattening deeply nested objects (use cautiously). |

---

## 4. Complete End-to-End Spring Boot Example

### A. JPA Entity (`User.java`)
```java
package com.example.app.entity;

import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "users")
@Getter @Setter
@NoArgsConstructor @AllArgsConstructor
public class User {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String fullName;
    private String email;
    private String passwordHash; // Sensitive: must NOT appear in Response DTO
    private String role;
}
```

### B. Request & Response DTOs
```java
package com.example.app.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import lombok.*;

// Incoming payload from client
@Getter @Setter
@NoArgsConstructor @AllArgsConstructor
public class CreateUserRequest {
    @NotBlank
    private String fullName;

    @Email @NotBlank
    private String email;

    @NotBlank
    private String password;
}

// Outgoing payload to client (passwordHash excluded)
@Getter @Setter
@NoArgsConstructor @AllArgsConstructor
public class UserResponse {
    private Long id;
    private String fullName;
    private String email;
    private String role;
}
```

### C. Service Layer (Constructor Injection)
```java
package com.example.app.service;

import com.example.app.dto.CreateUserRequest;
import com.example.app.dto.UserResponse;
import com.example.app.entity.User;
import com.example.app.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import org.modelmapper.ModelMapper;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
public class UserService {

    private final UserRepository userRepository;
    private final ModelMapper modelMapper;

    // 1. Request DTO -> Entity -> Save -> Response DTO
    public UserResponse createUser(CreateUserRequest request) {
        User user = modelMapper.map(request, User.class);
        user.setPasswordHash("hashed_" + request.getPassword());
        user.setRole("ROLE_USER");

        User savedUser = userRepository.save(user);
        return modelMapper.map(savedUser, UserResponse.class);
    }

    // 2. Fetch Single Entity -> Response DTO
    public UserResponse getUserById(Long id) {
        User user = userRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("User not found: " + id));
        return modelMapper.map(user, UserResponse.class);
    }

    // 3. Map a List of Entities -> List of DTOs (Java Streams)
    public List<UserResponse> getAllUsers() {
        return userRepository.findAll()
                .stream()
                .map(user -> modelMapper.map(user, UserResponse.class))
                .toList();
    }

    // 4. Partial Update onto an Existing Managed Entity (requires setSkipNullEnabled(true))
    public UserResponse updateUser(Long id, CreateUserRequest patchRequest) {
        User existingUser = userRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("User not found: " + id));

        // Copies only non-null fields from patchRequest onto existingUser
        modelMapper.map(patchRequest, existingUser);

        User updated = userRepository.save(existingUser);
        return modelMapper.map(updated, UserResponse.class);
    }
}
```

---

## 5. Custom Field Mappings (`TypeMap` & `Converter`)
When source and destination field names differ or require transformation (e.g., `firstName` + `lastName` -> `fullName`):

```java
@Bean
public ModelMapper modelMapper() {
    ModelMapper modelMapper = new ModelMapper();
    modelMapper.getConfiguration().setMatchingStrategy(MatchingStrategies.STRICT);

    // Custom TypeMap: Employee -> EmployeeDTO
    modelMapper.typeMap(Employee.class, EmployeeDTO.class).addMappings(mapper -> {
        // 1. Map differently named fields
        mapper.map(Employee::getEmpCode, EmployeeDTO::setEmployeeId);

        // 2. Flatten nested object property (employee.getDepartment().getName() -> dto.setDeptName())
        mapper.map(src -> src.getDepartment().getName(), EmployeeDTO::setDeptName);

        // 3. Explicitly skip a field
        mapper.skip(EmployeeDTO::setInternalSecret);
    });

    return modelMapper;
}
```

---

## 6. Important Caveats & Interview Gotchas

1. **Requires Default No-Arg Constructor & Setters (Watch Out with Java `record`s):**
   * ModelMapper instantiates destination classes via reflection using a **no-arg constructor** and populates fields via **setters** (or direct field access).
   * Because **Java `record`s are immutable** and lack a no-arg constructor and setters, ModelMapper does **not** work cleanly with Java `record`s out of the box.
2. **Runtime Reflection Overhead vs. Compile-Time Mapping (MapStruct):**
   * **ModelMapper** uses runtime reflection (easy zero-boilerplate setup, slightly slower on high-throughput hot paths, mapping errors surface at runtime).
   * **MapStruct** generates plain Java getter/setter code at **compile time** (zero reflection overhead, compile-time type safety, full Java `record` support).
   * *Interview Tip:* Mention that ModelMapper is great for rapid development, while **MapStruct** is preferred in high-throughput production microservices or when using Java `record` DTOs.
3. **Lazy-Loading (`LazyInitializationException`) Pitfall:**
   * If a JPA Entity has `@OneToMany(fetch = FetchType.LAZY)` collections and you call `modelMapper.map(entity, Dto.class)` **outside** an active `@Transactional` boundary, ModelMapper's getter calls will trigger Hibernate lazy loading and throw `LazyInitializationException`.
   * *Fix:* Either map inside a `@Transactional(readOnly = true)` service method, fetch associations eagerly with `JOIN FETCH` / `@EntityGraph`, or `skip()` the lazy collection in `TypeMap`.
4. **Always Set `MatchingStrategies.STRICT`:**
   * The default `STANDARD` strategy can silently map `customerId` into `orderCustomerId` or `id` when names partially overlap. `STRICT` eliminates unexpected field collisions.
