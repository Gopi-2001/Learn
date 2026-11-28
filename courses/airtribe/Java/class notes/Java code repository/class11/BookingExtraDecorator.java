package class11;

import java.util.List;

/**
 * DECORATOR PATTERN — abstract Decorator.
 *
 * Holds the BookableItem it wraps. Concrete extras only need to add their
 * incremental price + description bit; the stacking just falls out because
 * each subclass calls the wrapped item's price/description and adds to it.
 *
 * Implementing the same BookableItem interface is what lets a wrapped item
 * be passed wherever a plain BookableItem is expected (LSP).
 *
 * getSeats() is implemented ONCE here — by simple pass-through to whatever
 * is wrapped — because no extra (snack, parking) changes which seats a
 * booking covers. This is the general Decorator rule: a concrete decorator
 * only overrides the behaviour it actually changes; everything else it
 * inherits unmodified from the abstract decorator.
 */
public abstract class BookingExtraDecorator implements BookableItem {

    protected final BookableItem wrapped;

    protected BookingExtraDecorator(BookableItem wrapped) {
        if (wrapped == null) {
            throw new IllegalArgumentException("Decorator must wrap a non-null BookableItem.");
        }
        this.wrapped = wrapped;
    }

    @Override
    public List<Seat> getSeats() {
        return wrapped.getSeats();
    }
}
