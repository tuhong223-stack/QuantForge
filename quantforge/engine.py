from .paper import PaperBroker


def replay(bars, decide, cash, *, funding=None, **options):
    """Invoke decide(closed_bar, position) for execution at the following open."""
    broker = PaperBroker(cash, **options)
    rates = {} if funding is None else funding
    stream = iter(bars)
    end = object()
    current = next(stream, end)
    pending = None
    while current is not end:
        following = next(stream, end)
        broker.step(
            current, pending, funding=rates.get(current.time, 0), final=following is end
        )
        if following is not end and not broker.halted:
            pending = decide(current, broker.position)
        else:
            pending = None
        current = following
    return broker
