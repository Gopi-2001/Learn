package com.example.gk.Module1Introduction;


import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import org.springframework.stereotype.Component;
import org.springframework.stereotype.Controller;
import org.springframework.stereotype.Repository;
import org.springframework.stereotype.Service;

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
