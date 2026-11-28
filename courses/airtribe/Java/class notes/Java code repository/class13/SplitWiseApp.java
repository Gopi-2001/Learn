package class13;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * SplitWise — demo entry point for the Class 13 exercise.
 *
 * Four scenarios that together exercise every feature + every validation:
 *   1. Goa Trip          — Equal split, ALL 3 observers, removeObserver demo.
 *   2. Apartment         — Percentage split + Equal split, App + Logger observers.
 *   3. Office Lunch      — Exact split, Email + Logger observers.
 *   4. Validation showcase — every IllegalArgumentException rule, caught + printed.
 *
 * Patterns exercised end-to-end:
 *   SINGLETON  → ExpenseManager.getInstance()
 *   FACTORY    → SplitStrategyFactory.createXxx()
 *   STRATEGY   → EqualSplit / ExactSplit / PercentageSplit
 *   OBSERVER   → AppNotification / EmailNotification / ActivityLogger
 */
public class SplitWiseApp {

    public static void main(String[] args) {

        banner("SPLITWISE EXPENSE TRACKER — DEMO");

        ExpenseManager manager = ExpenseManager.getInstance();
        BalanceCalculator calc = new BalanceCalculator();

        // ── Users ────────────────────────────────────────────────────────────
        User alice = manager.createUser("Alice", "alice@email.com");
        User bob   = manager.createUser("Bob",   "bob@email.com");
        User carol = manager.createUser("Carol", "carol@email.com");
        User dave  = manager.createUser("Dave",  "dave@email.com");
        User eve   = manager.createUser("Eve",   "eve@email.com");   // not in any group, for validation demo

        // ════════════════════════════════════════════════════════════════════
        scenario("SCENARIO 1 — Goa Trip (EQUAL split, all observers, removeObserver demo)");
        // ════════════════════════════════════════════════════════════════════

        Group goaTrip = manager.createGroup("Goa Trip");
        goaTrip.addMember(alice);
        goaTrip.addMember(bob);
        goaTrip.addMember(carol);

        GroupObserver appObs   = new AppNotificationObserver();
        GroupObserver emailObs = new EmailNotificationObserver();
        GroupObserver logObs   = new ActivityLogger();
        goaTrip.addObserver(appObs);
        goaTrip.addObserver(emailObs);
        goaTrip.addObserver(logObs);

        // Alice pays hotel — Rs. 3000 ÷ 3 = Rs. 1000 each (all 3 observers fire)
        manager.addExpense(goaTrip, "Hotel", 3000.0, alice,
                SplitStrategyFactory.createEqual());

        // Now remove the email observer; next expense fires only App + Logger
        System.out.println("\n  >>> Removing email observer; next expense shows only [APP] + [LOG]");
        goaTrip.removeObserver(emailObs);

        // Bob pays food — Rs. 900 ÷ 3 = Rs. 300 each
        manager.addExpense(goaTrip, "Food", 900.0, bob,
                SplitStrategyFactory.createEqual());

        calc.printBalances(goaTrip);
        // Expected: Alice +1700, Bob -400, Carol -1300

        // ════════════════════════════════════════════════════════════════════
        scenario("SCENARIO 2 — Apartment (PERCENTAGE + EQUAL split)");
        // ════════════════════════════════════════════════════════════════════

        Group apartment = manager.createGroup("Apartment");
        apartment.addMember(alice);
        apartment.addMember(bob);
        apartment.addMember(dave);

        apartment.addObserver(new AppNotificationObserver());
        apartment.addObserver(new ActivityLogger());

        // Alice pays rent; split by room size percentages
        Map<User, Double> rentPct = new LinkedHashMap<>();
        rentPct.put(alice, 50.0);
        rentPct.put(bob,   30.0);
        rentPct.put(dave,  20.0);

        manager.addExpense(apartment, "Rent", 20000.0, alice,
                SplitStrategyFactory.createPercentage(rentPct));

        // Dave pays electricity — equal split
        manager.addExpense(apartment, "Electricity", 600.0, dave,
                SplitStrategyFactory.createEqual());

        calc.printBalances(apartment);
        // Expected: Alice +9800, Bob -6200, Dave -3600

        // ════════════════════════════════════════════════════════════════════
        scenario("SCENARIO 3 — Office Lunch (EXACT split)");
        // ════════════════════════════════════════════════════════════════════

        Group officeLunch = manager.createGroup("Office Lunch");
        officeLunch.addMember(alice);
        officeLunch.addMember(bob);
        officeLunch.addMember(carol);

        officeLunch.addObserver(new EmailNotificationObserver());
        officeLunch.addObserver(new ActivityLogger());

        // Bob pays; everyone's exact share is known from the bill
        Map<User, Double> exactShares = new LinkedHashMap<>();
        exactShares.put(alice, 250.0);
        exactShares.put(bob,   180.0);
        exactShares.put(carol, 120.0);

        manager.addExpense(officeLunch, "Team Lunch", 550.0, bob,
                SplitStrategyFactory.createExact(exactShares));

        calc.printBalances(officeLunch);
        // Expected: Alice -250, Bob +370, Carol -120

        // ════════════════════════════════════════════════════════════════════
        scenario("SCENARIO 4 — VALIDATION SHOWCASE");
        // ════════════════════════════════════════════════════════════════════
        // Every check from requirement #8 is exercised here.  Each call SHOULD
        // throw IllegalArgumentException; we catch + print to prove validations
        // fire with clear messages.

        // (a) amount must be > 0
        expectFailure("amount must be > 0", () ->
                manager.addExpense(goaTrip, "Bad amount", -100.0, alice,
                        SplitStrategyFactory.createEqual()));

        expectFailure("amount must be > 0 (zero)", () ->
                manager.addExpense(goaTrip, "Zero amount", 0.0, alice,
                        SplitStrategyFactory.createEqual()));

        // (b) exact shares must sum to total
        Map<User, Double> badExact = new LinkedHashMap<>();
        badExact.put(alice, 100.0);
        badExact.put(bob,   100.0);
        badExact.put(carol, 100.0);   // total 300, but expense will be 500
        expectFailure("exact shares mismatch", () ->
                manager.addExpense(goaTrip, "Bad exact", 500.0, alice,
                        SplitStrategyFactory.createExact(badExact)));

        // (c) percentages must sum to 100
        Map<User, Double> badPct = new LinkedHashMap<>();
        badPct.put(alice, 60.0);
        badPct.put(bob,   30.0);
        badPct.put(carol, 5.0);       // sums to 95
        expectFailure("percentages don't sum to 100", () ->
                manager.addExpense(goaTrip, "Bad percent", 1000.0, alice,
                        SplitStrategyFactory.createPercentage(badPct)));

        // (d) payer must be a group member (Eve is in no group)
        expectFailure("payer is not a group member", () ->
                manager.addExpense(goaTrip, "Stranger pays", 100.0, eve,
                        SplitStrategyFactory.createEqual()));

        // (e) group must have at least one member
        Group emptyGroup = manager.createGroup("Empty Group");
        expectFailure("group has no members", () ->
                manager.addExpense(emptyGroup, "Anything", 100.0, alice,
                        SplitStrategyFactory.createEqual()));

        // (f) blank required fields
        expectFailure("blank description", () ->
                manager.addExpense(goaTrip, "  ", 100.0, alice,
                        SplitStrategyFactory.createEqual()));

        expectFailure("blank user name", () ->
                manager.createUser("", "ghost@email.com"));

        expectFailure("blank group name", () ->
                manager.createGroup(null));

        // (g) nulls everywhere
        expectFailure("null strategy", () ->
                manager.addExpense(goaTrip, "No strategy", 100.0, alice, null));

        expectFailure("null group", () ->
                manager.addExpense(null, "No group", 100.0, alice,
                        SplitStrategyFactory.createEqual()));

        expectFailure("null paidBy", () ->
                manager.addExpense(goaTrip, "No payer", 100.0, null,
                        SplitStrategyFactory.createEqual()));

        expectFailure("null observer", () ->
                goaTrip.addObserver(null));

        expectFailure("null member", () ->
                goaTrip.addMember(null));

        // ════════════════════════════════════════════════════════════════════
        scenario("SINGLETON VERIFICATION");
        // ════════════════════════════════════════════════════════════════════

        ExpenseManager m1 = ExpenseManager.getInstance();
        ExpenseManager m2 = ExpenseManager.getInstance();
        System.out.println("  Same ExpenseManager instance: " + (m1 == m2));

        // ════════════════════════════════════════════════════════════════════
        banner("DEMO COMPLETE");
        System.out.println("  Patterns exercised:");
        System.out.println("    SINGLETON  → ExpenseManager.getInstance()");
        System.out.println("    FACTORY    → SplitStrategyFactory.createXxx()");
        System.out.println("    STRATEGY   → Equal / Exact / Percentage split");
        System.out.println("    OBSERVER   → App / Email / ActivityLogger notifications");
        System.out.println("  Validations exercised: (a)–(g) from problem statement #8");
        System.out.println();
    }

    // ── Test helper: run an action, expect it to throw IllegalArgumentException ──
    private static void expectFailure(String label, Runnable action) {
        try {
            action.run();
            System.out.printf("  [FAIL]  %-40s — expected exception but none thrown!%n", label);
        } catch (IllegalArgumentException e) {
            System.out.printf("  [✓]     %-40s → %s%n", label, e.getMessage());
        }
    }

    private static void banner(String title) {
        String line = "═".repeat(title.length() + 4);
        System.out.println("╔" + line + "╗");
        System.out.println("║  " + title + "  ║");
        System.out.println("╚" + line + "╝");
    }

    private static void scenario(String title) {
        System.out.println();
        System.out.println("──────────────────────────────────────────────────────────────");
        System.out.println("  " + title);
        System.out.println("──────────────────────────────────────────────────────────────");
    }
}
