
class OnedatautilException(Exception):
    """
    Base class for all Onedatautil's errors.

    Each custom exception should be derived from this class.
    """

    status_code = 500


