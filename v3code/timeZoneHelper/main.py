''' Time zone related function are stored here'''

import datetime as dt
import pytz
from v3code.confige import main as C


def getTimezone(databaseName:str):

    """
    Get the timezone associated with a given database name.

    Parameters:
    - databaseName (str): The name of the database. ex r_nytt_factory1

    Returns:
    - str: The timezone associated with the database. If the database name is
      found in C.FACTORY_VS_TIMEZONE, the corresponding timezone is returned.
      Otherwise, the default timezone C.SWEDEN_TIMEZONE is returned.
    """

    if databaseName in C.FACTORY_VS_TIMEZONE:
        return C.FACTORY_VS_TIMEZONE[databaseName]
    return C.SWEDERN_TIMEZONE

def getCurruntTime(databaseName:str):
    '''
     Get the current time in the timezone associated with a given database name.

    Parameters:
    - databaseName (str): The name of the database. ex r_nytt_factory1

    Returns:
    - datetime.datetime: The current time in the timezone associated with the
      specified database. The timezone is determined using the `getTimezone` function.
    '''
    tz = pytz.timezone(getTimezone(databaseName))
    return dt.datetime.now(tz).replace(tzinfo=None)
