package com.example.gk.Module1Introduction;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Scope;

/*
 * NOTE - CGLIB (Code Generation Library):
 * 1. A bytecode library Spring uses at runtime to dynamically create a SUBCLASS (proxy)
 *    of your regular Java classes (e.g., MyClass$$SpringCGLIB extends MyClass).
 * 2. Used to intercept method calls for features like @Configuration, @Transactional, and @Cacheable.
 * 3. Rule: Never make @Configuration classes or @Bean/@Transactional methods 'final',
 *    because CGLIB cannot inherit or override 'final' code.
 *
 *    No final classes or methods: Because CGLIB works by extending your class (extends) and
 *    overriding methods, you cannot mark a @Configuration class or @Bean method as
 *    final—otherwise Java blocks CGLIB from subclassing it, and Spring will throw an error.
 */

/*
 * NOTE - @Configuration:
 * 1. Marks a class as a source of @Bean definitions for the Spring IoC container.
 * 2. Meta-annotated with @Component, so it is auto-detected during @ComponentScan.
 * 3. Uses CGLIB proxies by default (proxyBeanMethods = true) so inter-bean method calls
 *    return the same managed singleton instance instead of creating new objects.
 */

/*
 * NOTE - @Component vs. @Configuration (Simple):
 * - @Component     : Placed on YOUR class. Tells Spring to automatically create and manage it.
 * - @Configuration : Placed on a SETUP class. Holds @Bean methods where you manually build
 *                    and configure objects (great for third-party library classes).
 *
 *   @Component tells Spring "manage this single class as a bean," while @Configuration
 *   tells Spring "this class is a factory that creates and wires up multiple beans."
 */


@Configuration
public class AppConfig {

    @Bean
    // @Scope("prototype")
    // Helps to create Seperate Object for new @Autowire Bean Injection
    // Here we define how the bean should be created thus we use `new` keyword here
    PaymentService paymentService() {
        // One can define some more logic before bean creation
        System.out.println("Creating Using @Configuration ...... ");
        return new PaymentService();
    }

}

