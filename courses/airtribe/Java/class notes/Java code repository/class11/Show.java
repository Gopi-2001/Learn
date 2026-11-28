package class11;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * A scheduled showing of a Movie at a particular theater + time.
 *
 * Holds a show-level base price (e.g. premium-format surcharge) added to
 * each booking on top of the per-seat price.
 *
 * SEAT INVENTORY (not a GoF pattern — plain mutual exclusion):
 * A Show owns the fixed layout of seats for that showing and which of them
 * are already booked. This is deliberately NOT the Decorator/Strategy/
 * Observer trio the rest of class11 teaches — it's just a shared mutable
 * resource (bookedSeats) that multiple threads (concurrent users booking
 * the same show) can hit at once, so every read/write of it goes through
 * `seatLock`. reserveSeats() does its "is it free?" check and "mark it
 * taken" write inside ONE synchronized block, which is what closes the
 * classic race:
 *
 *   Thread A: check A5 -> free
 *   Thread B: check A5 -> free      (A hasn't marked it yet)
 *   Thread A: mark A5 booked
 *   Thread B: mark A5 booked        -> both think they got A5!
 *
 * synchronized(seatLock) forces the whole check-then-act sequence to run as
 * one atomic unit per seat set, so only one of two racing threads can ever
 * win the same seat. We lock on a private `seatLock` object rather than
 * `this` so nothing outside this class can accidentally block (or be
 * blocked by) our seat bookkeeping.
 */
public class Show {

    private final String showId;
    private final Movie  movie;
    private final String theaterName;
    private final String showTime;       // kept as String to keep the demo dependency-free
    private final double basePrice;

    private final List<Seat> allSeats;          // fixed layout, set once at construction
    private final Set<Seat>  bookedSeats = new HashSet<>();  // guarded by seatLock
    private final Object     seatLock = new Object();

    public Show(String showId, Movie movie, String theaterName,
                String showTime, double basePrice, List<Seat> allSeats) {
        if (allSeats == null || allSeats.isEmpty()) {
            throw new IllegalArgumentException("A show needs at least one seat.");
        }
        this.showId      = showId;
        this.movie       = movie;
        this.theaterName = theaterName;
        this.showTime    = showTime;
        this.basePrice   = basePrice;
        this.allSeats    = new ArrayList<>(allSeats);
    }

    public String getShowId()      { return showId; }
    public Movie  getMovie()       { return movie; }
    public String getTheaterName() { return theaterName; }
    public String getShowTime()    { return showTime; }
    public double getBasePrice()   { return basePrice; }

    /** Seats not yet booked, in layout order. Safe to call while others are booking. */
    public List<Seat> getAvailableSeats() {
        synchronized (seatLock) {
            List<Seat> available = new ArrayList<>(allSeats);
            available.removeAll(bookedSeats);
            return available;
        }
    }

    /**
     * Atomically checks and reserves every seat in {@code seats}: either ALL
     * of them get marked booked, or (if even one is already taken) NONE do —
     * so a caller never ends up holding half a reservation. Returns whether
     * the reservation succeeded.
     */
    public boolean reserveSeats(List<Seat> seats) {
        synchronized (seatLock) {
            for (Seat seat : seats) {
                if (bookedSeats.contains(seat)) {
                    return false;   // someone else already holds this seat
                }
            }
            bookedSeats.addAll(seats);
            return true;
        }
    }

    /** Frees a previously reserved set of seats, e.g. when payment is declined. */
    public void releaseSeats(List<Seat> seats) {
        synchronized (seatLock) {
            bookedSeats.removeAll(seats);
        }
    }

    @Override
    public String toString() {
        return movie.getTitle() + "  @ " + theaterName + "  on " + showTime;
    }
}
