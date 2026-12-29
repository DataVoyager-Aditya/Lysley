"""Does several things at once.

Nearly all our time goes into waiting for an AI that thinks, and one can wait for twelve answers as easily as for one. Our first real
course took 29 minutes, because we asked one question after the other.
"""

from concurrent.futures import FIRST_EXCEPTION, ThreadPoolExecutor, wait

AT_ONCE = 12  # Sarvam answers about 60 questions a minute for each model, and most of them take it 5 to 15 seconds


def all_at_once(do, things):
    """[do(thing) for thing in things], but several at once. If one of them fails, those that haven't begun yet never do."""
    with ThreadPoolExecutor(AT_ONCE) as threads:
        jobs = [threads.submit(do, thing) for thing in things]
        try:
            done, _ = wait(jobs, return_when=FIRST_EXCEPTION)
            for job in jobs:
                if job in done:
                    job.result()  # raises what went wrong in it
            return [job.result() for job in jobs]
        except BaseException:  # also Ctrl + C
            threads.shutdown(wait=False, cancel_futures=True)
            raise
