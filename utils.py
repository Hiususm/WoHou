# %%[Imports]
import datetime as dt
import warnings

import pandas as pd

import params as prms

# %%[Internal Funcs]
def lstdff(cats, excats):
    return list(set(cats).difference(set(excats)))

def nxtyr(start):
    # Same calendar day one year later. 29 Feb maps to 28 Feb instead of crashing.
    return pd.Timestamp(start) + pd.DateOffset(years=1)

def nmbrwks(start, end):
    # Number of weeks from 'start' to 'end' (both days inclusive).
    # At least 1 week (avoids division by ~0 right after the start)
    # and at most 52 weeks (one full year, same convention as per="year").
    days = (pd.Timestamp(end).normalize() - pd.Timestamp(start).normalize()).days + 1
    return min(52, max(1, days / 7))

def cmptdltks(start):
    # Weeks from 'start' to the end of its calendar year.
    if not isinstance(start, dt.datetime):
        raise Exception(f"'start' has to be datetime but is {start}")
    return nmbrwks(start, dt.datetime(start.year, 12, 31))

def smtm(w, cat=""):
    # Total time (Timedelta) in 'w'.
    # cat == "": all categories except EXCLUDEDCATEGORIES.
    # cat == "TA" etc.: only that category.
    if cat == "":
        return w.loc[~w["category"].isin(prms.EXCLUDEDCATEGORIES), "diff"].sum()
    return w["diff" + cat].sum()

def frmthm(hours):
    # 41.5 -> "41:30"
    minutes = int(round(hours * 60))
    return "{:02}:{:02}".format(minutes // 60, minutes % 60)

def cntrimport(path, prsdts = 0, skprows =1):
    wh = pd.read_csv(path, parse_dates=[prsdts], skiprows=skprows)
    wh["category"] = wh["category"].str.strip()
    if not wh["category"].isin(prms.CATEGORIES).all():
        raise Exception("There is a wrong Category\n"
                        f"in line {wh[~wh['category'].isin(prms.CATEGORIES)]}")
    for ind in ["start", "end"]:
        wh[ind] = wh[ind].apply(lambda x: dt.datetime.strptime(x.strip(), '%H-%M'))
    wh = ppnddffrncs(wh)
    # Cumulative sums below need chronological order.
    # The original index is kept, so row numbers still refer to the csv.
    wh = wh.sort_values(["date", "start"], kind="stable")
    return wh

def ppndwkhrssm(wh, start):
    # Weekly sums are grouped by ISO year and ISO week.
    # (Grouping by ISO week and calendar year mixed up the weeks around New Year.)
    # Running totals (weeksum_total) restart every calendar year.
    iso = wh["date"].dt.isocalendar()
    wh = wh.assign(isoyear=iso["year"], week=iso["week"], year=wh["date"].dt.year)
    incl = ~wh["category"].isin(prms.EXCLUDEDCATEGORIES)
    grouped = wh.groupby(["isoyear", "week"])
    groupey = wh.groupby("year")
    grouped_ = wh.loc[incl, :].groupby(["isoyear", "week"])
    groupey_ = wh.loc[incl, :].groupby("year")
    for cat in ([""] + prms.CATEGORIES):
        if cat == "":
            wh["weeksum" + cat] = grouped_["diff" + cat].transform("sum")
            wh["weeksum_total" + cat] = groupey_["diff" + cat].transform("cumsum")
        else:
            wh["weeksum" + cat] = grouped["diff" + cat].transform("sum")
            wh["weeksum_total" + cat] = groupey["diff" + cat].transform("cumsum")
    wh = wh.drop(columns=["isoyear", "week", "year"])
    return wh

def chckclndr(calendar, wh, start):
    if not (isinstance(calendar, str) or
            isinstance(calendar, bool)):
        raise Exception("Calendar has the wrong type.")
    if isinstance(calendar, str):
        if "calendar" in calendar:
            calendar = True
        else:
            calendar = False
    if calendar:
        # Calendar year of 'start', counted from 'start' on. This is the same
        # period the weekly averages divide by (see cmptdltks).
        cond = (wh["date"].dt.year == start.year) & (start <= wh["date"])
        w = wh.loc[cond, :]
    else:
        # Contract year: [start, start + 1 year). The end is excluded,
        # so the anniversary day belongs to the next contract year only.
        cond = (start <= wh["date"]) & (wh["date"] < nxtyr(start))
        w = wh.loc[cond, :]
    return w

def cmptvrgfrwks(wh, start, col="weeksum",
                              format_to_HM=True,
                              per="year"):
    if per not in prms.PERLIST:
        raise Exception(f"'per' has to be one of {prms.PERLIST} but is {per}")
    w = chckclndr(per, wh, start)
    today = dt.datetime.now()
    if per == "calendaryear":
        div = cmptdltks(start)
    elif per == "calendarweek":
        div = nmbrwks(start, min(today, dt.datetime(start.year, 12, 31)))
    elif per == "year":
        div = 52
    elif per == "week":
        div = nmbrwks(start, min(today, nxtyr(start) - dt.timedelta(days=1)))
    # Sum the single entries inside the period. (Summing weekly sums counted
    # hours from days before 'start' if 'start' was in the middle of a week.)
    total = smtm(w, col[len("weeksum"):])
    aver = total.total_seconds() / (div * prms.HLDYCRR)

    if format_to_HM:
        hours = aver // 3600
        aver = aver - (hours * 3600)
        minutes = aver // 60
        seconds = aver - (minutes * 60)
        return hours, minutes, seconds
    else:
        return aver

def chckdffs(wh):
    neg = wh["diff"] < pd.Timedelta(0)
    if neg.any():
        raise Exception("There is an Error in the reported time.\n"
                        " Negative time difference "
                        f"at line: {wh.index[neg][0]}\n"
                        f"{wh.loc[neg, ['date', 'start', 'end', 'category']]}")

    perday = wh.groupby(wh["date"].dt.date)["diff"].sum()
    over = perday[perday > pd.to_timedelta(24, unit="h")]
    if len(over) > 0:
        rows = wh.loc[wh["date"].dt.date == over.index[0], :]
        raise Exception("There is an Error in the reported time.\n"
                        " Day with more than 24h "
                        f"at: {list(rows.index)}\n"
                        f"{rows[['date', 'start', 'end', 'category']]}")
    return None

def ppnddffrncs(wh):
    wh = wh.assign(diff=wh["end"] - wh["start"])
    chckdffs(wh)
    for cat in prms.CATEGORIES:
        wh["diff" + cat] = wh.loc[wh["category"] == cat,
        "end"] - wh.loc[wh["category"] == cat,
        "start"]
    return wh

def prntvrg(wh, start, col, calendar):
    ret = cmptvrgfrwks(wh, start,
                       col=col,
                       format_to_HM=True,
                       per="calendaryear" if calendar else "year")
    ret_str = '{:02}:{:02}:{:02}'.format(int(ret[0]),
                                         int(ret[1]),
                                         int(ret[2]))
    ret_1 = cmptvrgfrwks(wh, start,
                         col=col,
                         format_to_HM=True,
                         per="calendarweek" if calendar else "week")
    ret_1str = '{:02}:{:02}:{:02}'.format(int(ret_1[0]),
                                          int(ret_1[1]),
                                          int(ret_1[2]))
    if col == "weeksum":
        print(f"Average time worked per {'calendar ' if calendar else 'contract '}week in the running ",
              f"year is: {ret_str} of {prms.TOTALTIMEDICT['TT']}h in total.\n",
              f"Time worked per {'calendar ' if calendar else 'contract '}week is on average {ret_1str}.\n\n",
              sep="")
        if (ret[0] + ret[1] / 60) >= prms.TOTALTIMEDICT["TT"]:
            warnings.warn("Total time requirement fulfilled for this year.")
    elif col[7:] in lstdff(prms.CATEGORIES, prms.EXCLUDEDCATEGORIES):
        if (ret[0] + ret[1] / 60) >= prms.TOTALTIMEDICT[col[7:]]:
            warnings.warn(f"'{prms.CATEGODICT[col[7:]]}' time requirement fulfilled for this year.")
        print(f"Average worked for {prms.CATEGODICT[col[7:]]} per {'calendar ' if calendar else 'contract '}week ",
              f"in the running {'calendar ' if calendar else 'contract '}year is: "
              f"{ret_str} of <{prms.TOTALTIMEDICT[col[7:]]}h in total.\n",
              f"Time worked per {'calendar ' if calendar else 'contract '}week for {prms.CATEGODICT[col[7:]]}",
              f" is on average {ret_1str}.\n\n",
              sep="")
    elif col[7:] in prms.EXCLUDEDCATEGORIES:
        print(f"Average {prms.CATEGODICT[col[7:]]} used per {'calendar ' if calendar else 'contract '}week ",
              f"in the running {'calendar ' if calendar else 'contract '}year is: "
              f"{ret_str} of >{prms.TOTALTIMEDICT[col[7:]]}h in total.\n",
              f"{prms.CATEGODICT[col[7:]]} used per {'calendar ' if calendar else 'contract '}week ",
              f"is on average {ret_1str}.\n\n",
              sep="")
    else:
        raise Exception("There is a category which is not classified correctly.")
    return None
