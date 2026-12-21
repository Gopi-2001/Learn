package com.example.gk.Module1Introduction;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;


/*
 * CommandLineRunner (org.springframework.boot.CommandLineRunner)
 * -------------------------------------------------------------
 * - Functional interface with a single method: void run(String... args) throws Exception
 * - Executes automatically ONCE right after the Spring ApplicationContext is fully loaded
 *   and all beans are initialized, just before the app starts accepting traffic.
 * - Common uses: Database seeding, startup health checks, loading caches, or running CLI tasks.
 * - Multiple runners can be sequenced using @Order(1) or implementing the Ordered interface.
 * - Note: Throwing an exception inside run() will fail startup and shut down the application.
 * - Alternative: Use ApplicationRunner if you need parsed arguments (--key=value) instead of raw String[].
 */


@SpringBootApplication
public class Module1IntroductionApplication implements CommandLineRunner {

	// Below statement Will throw Null Pointer Exception
	// PaymentService paymentServiceObject  = null;

	/*
	 * @Autowired (org.springframework.beans.factory.annotation.Autowired)
	 * -------------------------------------------------------------------
	 * - Enables automatic Dependency Injection (DI) by Spring's IoC container.
	 * - Matches beans primarily by TYPE (resolves conflicts using @Qualifier or @Primary).
	 * - Injection types: Constructor (recommended), Setter, or Field (avoid for testability).
	 * - Note: Optional on a single-constructor class (Spring injects it automatically since 4.3).
	 * - Throws NoSuchBeanDefinitionException if no matching bean exists (use required = false if optional).
	 */

	/*
	 * NOTE - @Autowired Injection Types (Constructor vs. Setter vs. Field):
	 *
	 * 1. Constructor Injection (RECOMMENDED):
	 *    - Syntax : public OrderService(PaymentRepository repo) { this.repo = repo; }
	 *    - Pros   : Allows 'final' (immutable) fields, guarantees required dependencies at startup,
	 *               and makes plain unit testing easy (new OrderService(mockRepo)).
	 *    - Tip    : @Autowired is optional if the class has only one constructor (Spring 4.3+).
	 *
	 * 2. Setter Injection:
	 *    - Syntax : @Autowired public void setRepo(PaymentRepository repo) { this.repo = repo; }
	 *    - Pros   : Useful for optional dependencies or swapping dependencies after object creation.
	 *    - Cons   : Fields cannot be 'final'; risks NullPointerException if setter isn't called.
	 *
	 * 3. Field Injection (AVOID FOR TESTABILITY):
	 *    - Syntax : @Autowired private PaymentRepository repo;
	 *    - Cons   : Cannot use 'final', hides dependencies, and requires Spring context or reflection
	 *               during unit tests instead of simple constructor calls.
	 */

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
