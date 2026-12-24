"""Countable error spending. No resets, optional-look substitutions or alpha refunds."""
from math import pi,log,exp

def log_weight(index):
    if type(index) is not int or index<1:
        raise ValueError('Spending indices must be positive integers')
    return log(6/pi**2)-2*log(index)

def allowances(alpha,version,cohort,look,strata):
    if not 0<alpha<1 or type(strata) is not int or strata<1:
        raise ValueError('Invalid family allowance or strata')
    total=log(alpha)+log_weight(version)+log_weight(cohort)
    return dict(log_selection=total-log(2),
                log_response=total-log(2)-log(2*strata)+log_weight(look),
                cohort_allowance=exp(total),scheme='version/cohort/look inverse-square spending v1')
