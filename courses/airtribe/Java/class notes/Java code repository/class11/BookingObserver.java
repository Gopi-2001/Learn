package class11;

/**
 * OBSERVER PATTERN — Observer interface.
 *
 * Implemented by anything that wants to react to a Booking's status changes.
 * Booking (the Subject) doesn't know about concrete observers — that's the
 * loose coupling we're after (DIP).
 *
 * One method only — ISP: don't make implementers carry methods they don't need.
 */
public interface BookingObserver {
    void update(Booking booking);
}
