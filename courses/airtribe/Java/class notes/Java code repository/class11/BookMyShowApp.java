package class11;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.stream.Collectors;

/**
 * BookMyShow — demo entry point for the class11 exercise.
 *
 * Four short scenarios that together exercise all three GoF patterns PLUS
 * the seat-inventory/thread-safety fix (which is NOT a GoF pattern — see
 * the big comment on Show and CLASS_DIAGRAM.txt section 4):
 *   1. Simple UPI booking with a stack of add-ons (Snack + Parking).
 *   2. Premium credit-card booking with no add-ons.
 *   3. BONUS — a copy-cat booking for Alice's already-booked seats, proving
 *      Show remembers what's booked (sequential, no threads needed).
 *   4. Two users racing for the exact same seat at the same instant, proving
 *      Show.reserveSeats() can't be tricked into double-booking under
 *      concurrency.
 *
 * Each scenario prints its progress so the pattern interactions are visible.
 */
public class BookMyShowApp {

    public static void main(String[] args) throws InterruptedException {

        banner("BOOKMYSHOW MOVIE TICKET BOOKING — DEMO");

        // ── Catalogue ───────────────────────────────────────────────────
        Movie movie1 = new Movie("Interstellar", "English", 169);
        Movie movie2 = new Movie("3 Idiots",     "Hindi",   170);

        // Every show gets its OWN seat layout/inventory — "A1" on show1 and
        // "A1" on show2 are different Seat objects tracked independently.
        Show show1 = new Show("SHOW01", movie1, "PVR Forum",
                "2026-05-20 19:30", 200.0, buildSeatLayout());
        Show show2 = new Show("SHOW02", movie2, "INOX Garuda",
                "2026-05-21 21:00",  50.0, buildSeatLayout());

        BookingManager manager = new BookingManager();

        // ── SCENARIO 1: 2 Premium seats + Snack + Parking, paid via UPI ─
        scenario("SCENARIO 1 — UPI booking with stacked add-ons");

        // Seats are picked FROM the show's live inventory (never invented on
        // the spot) so what a customer books is guaranteed to be a real,
        // currently-free seat on that show.
        List<Seat> aliceSeats = show1.getAvailableSeats().stream()
                .filter(s -> s.getType() == SeatType.PREMIUM)
                .limit(2)
                .collect(Collectors.toList());

        BookableItem aliceItem = new BasicBookingItem(aliceSeats);
        aliceItem = new SnackComboExtra(aliceItem);
        aliceItem = new ParkingExtra(aliceItem);

        Booking aliceBooking = new Booking(
                "BMS001", "Alice", show1, aliceItem,
                new UpiPaymentStrategy("alice@upi"));
        aliceBooking.addObserver(new EmailNotifier("alice@example.com"));
        aliceBooking.addObserver(new SmsNotifier("+91-99999-12345"));

        aliceBooking.printSummary();
        manager.process(aliceBooking);

        // ── SCENARIO 2: 1 Recliner + 1 Regular, no extras, paid by Card ─
        scenario("SCENARIO 2 — Credit-card booking, no extras");

        List<Seat> bobSeats = new ArrayList<>();
        bobSeats.add(show2.getAvailableSeats().stream()
                .filter(s -> s.getType() == SeatType.RECLINER).findFirst().orElseThrow());
        bobSeats.add(show2.getAvailableSeats().stream()
                .filter(s -> s.getType() == SeatType.REGULAR).findFirst().orElseThrow());

        BookableItem bobItem = new BasicBookingItem(bobSeats);

        Booking bobBooking = new Booking(
                "BMS002", "Bob", show2, bobItem,
                new CreditCardPaymentStrategy("Bob R.", "4111222233334444"));
        bobBooking.addObserver(new EmailNotifier("bob@example.com"));
        bobBooking.addObserver(new SmsNotifier("+91-88888-44444"));

        bobBooking.printSummary();
        manager.process(bobBooking);

        // ── BONUS: copy-cat booking for Alice's seats — must be rejected ─
        scenario("BONUS — Eve tries to book Alice's exact seats right after");

        BookableItem eveItem = new BasicBookingItem(aliceSeats);
        Booking eveBooking = new Booking(
                "BMS001-COPY", "Eve", show1, eveItem,
                new UpiPaymentStrategy("eve@upi"));
        eveBooking.addObserver(new EmailNotifier("eve@example.com"));

        eveBooking.printSummary();
        manager.process(eveBooking);
        System.out.println("  -> Show1 remembered Alice's booking, so Eve's request was rejected"
                + " without ever charging her card.");

        // ── SCENARIO 3: concurrent race for the SAME seat ──────────────
        scenario("SCENARIO 3 — Charlie and Dave race for the SAME seat");

        Seat contested = show1.getAvailableSeats().stream()
                .filter(s -> s.getRow().equals("D"))
                .findFirst()
                .orElseThrow();
        System.out.println("  Both will try to book seat " + contested.label()
                + " at (almost) the same instant ...");

        // startSignal holds both threads at the starting line so they hit
        // Show.reserveSeats() as close to simultaneously as the JVM allows —
        // this is what actually exercises the synchronized(seatLock) guard
        // instead of just letting one thread finish before the other starts.
        CountDownLatch startSignal = new CountDownLatch(1);
        Thread charlie = new Thread(() ->
                raceForSeat("BMS003", "Charlie", show1, contested, manager, startSignal));
        Thread dave = new Thread(() ->
                raceForSeat("BMS004", "Dave", show1, contested, manager, startSignal));

        charlie.start();
        dave.start();
        startSignal.countDown();   // release both at once
        charlie.join();
        dave.join();

        System.out.println("\n  -> exactly one of Charlie/Dave is CONFIRMED, the other is"
                + " SEATS_UNAVAILABLE — never both, and never neither.");
        System.out.println("     That guarantee comes from Show.reserveSeats() treating"
                + " \"check if free\" + \"mark booked\" as ONE atomic step.");

        // ── Wrap-up ─────────────────────────────────────────────────────
        banner("DEMO COMPLETE");
        System.out.println("  GoF patterns exercised:");
        System.out.println("    STRATEGY   -> UPI / Credit Card payment");
        System.out.println("    OBSERVER   -> Email / SMS notifiers");
        System.out.println("    DECORATOR  -> Snack Combo + Parking Pass over base item");
        System.out.println("  Not a GoF pattern, but just as essential:");
        System.out.println("    Show's synchronized seat inventory -> no lost seats, no double-booking");
        System.out.println();
    }

    /**
     * Builds one show's seat layout: 3 Premium (row A), 3 Premium (row B),
     * 5 Regular (row D), 3 Recliner (row K). A fresh list per call, so each
     * Show gets its own independent inventory.
     */
    private static List<Seat> buildSeatLayout() {
        List<Seat> seats = new ArrayList<>();
        for (int i = 1; i <= 3; i++) seats.add(new Seat("A", i, SeatType.PREMIUM));
        for (int i = 1; i <= 3; i++) seats.add(new Seat("B", i, SeatType.PREMIUM));
        for (int i = 1; i <= 5; i++) seats.add(new Seat("D", i, SeatType.REGULAR));
        for (int i = 1; i <= 3; i++) seats.add(new Seat("K", i, SeatType.RECLINER));
        return seats;
    }

    /**
     * Waits for the shared start signal, then builds and processes a
     * one-seat UPI booking for {@code userName}. Run on its own thread so
     * two of these can genuinely race for the same seat.
     */
    private static void raceForSeat(String bookingId, String userName, Show show, Seat seat,
                                     BookingManager manager, CountDownLatch startSignal) {
        try {
            startSignal.await();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return;
        }

        BookableItem item = new BasicBookingItem(List.of(seat));
        Booking booking = new Booking(bookingId, userName, show, item,
                new UpiPaymentStrategy(userName.toLowerCase() + "@upi"));
        booking.addObserver(new EmailNotifier(userName.toLowerCase() + "@example.com"));

        manager.process(booking);
        booking.printSummary();
    }

    // ── tiny presentation helpers ───────────────────────────────────────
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
