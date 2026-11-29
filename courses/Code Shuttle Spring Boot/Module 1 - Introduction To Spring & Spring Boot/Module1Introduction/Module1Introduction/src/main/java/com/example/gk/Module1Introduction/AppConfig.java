package com.example.gk.Module1Introduction;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Scope;

@Configuration
public class AppConfig {

    @Bean
    // @Scope("prototype")
    // Helps to create Seperate Object for new @Autowire Bean Injection
    PaymentService paymentService() {
        System.out.println("Creating Using @Configuration ...... ");
        return new PaymentService();
    }

}

