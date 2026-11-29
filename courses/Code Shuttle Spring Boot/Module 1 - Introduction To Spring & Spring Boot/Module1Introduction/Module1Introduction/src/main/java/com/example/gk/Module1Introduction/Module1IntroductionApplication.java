package com.example.gk.Module1Introduction;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class Module1IntroductionApplication implements CommandLineRunner {

	// Will throw Null Pointer Exception
	// PaymentService paymentServiceObject  = null;

	// Helps to inject an Object
	@Autowired
	PaymentService paymentServiceObj1;

	// By Default Scope for Bean is Singleton unless specified like @Scope("prototype"), so here both
	// will point to same object
	@Autowired
	PaymentService paymentServiceObj2;

	public static void main(String[] args) {
		SpringApplication.run(Module1IntroductionApplication.class, args);

//		PaymentService paymentServiceObject  = new PaymentService();
//
//		paymentServiceObject.pay();
	}

	@Override
	public void run(String ...args){

		System.out.println("Object1 - " + paymentServiceObj1.hashCode());

		System.out.println("Object2 - " + paymentServiceObj2.hashCode());

		paymentServiceObj1.pay();

		paymentServiceObj2.pay();
	}
}
