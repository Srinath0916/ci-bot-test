# More intentionally bad code to trigger flake8 errors
import sys,os,json
def terrible_function(x,y,z):
    if x==1:print("no spaces")
    elif y==2:return"bad formatting"
    else:
        very_long_line_that_exceeds_the_maximum_line_length_limit_and_should_trigger_flake8_error_because_it_is_way_too_long_for_pep8_standards
    return None