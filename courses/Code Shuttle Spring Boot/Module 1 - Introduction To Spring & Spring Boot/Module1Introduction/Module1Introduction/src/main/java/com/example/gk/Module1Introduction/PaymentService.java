package com.example.gk.Module1Introduction;


import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import org.springframework.stereotype.Component;
import org.springframework.stereotype.Controller;
import org.springframework.stereotype.Repository;
import org.springframework.stereotype.Service;


/*
 * NOTE - How to Create Spring Beans:
 *
 * 1. Using @Component & Stereotype Annotations (Class-level, auto-detected via @ComponentScan):
 *    - @Component      : Generic Spring-managed bean
 *    - @Service        : Business / service logic layer
 *    - @Repository     : Database / persistence layer (adds automatic DB exception translation)
 *    - @Controller     : Web MVC layer (returns HTML views)
 *    - @RestController : REST API layer (@Controller + @ResponseBody; returns JSON/XML)
 *
 * 2. Using @Bean inside a @Configuration Class (Method-level, manual bean creation):
 *    - Ideal for third-party library classes (where you can't edit the source code to add @Component)
 *      or when custom initialization logic is needed before returning the object.
 */


// @Component - signifies that springframework should create & manage Object of this class
@Component

// All the below three annotation are extending from @Component Annotation
//@Service
//@Controller
//@Repository
public class PaymentService {

    public void pay() {
        System.out.println("paymentService ....");
    }

    @PostConstruct
    public void initAnyName(){
        System.out.println("Printing after Bean and all it dependency injection has been created.....");
    }

    @PreDestroy
    public void destroyAnyName(){
        System.out.println("Printing Just Before Bean is getting Destroyed.......");
    }

}
