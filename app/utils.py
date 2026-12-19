CHARSET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def encode_base62(number:int ) :
    # Implement the conversion algorithm
    if number < 0:
        raise ValueError("Number cannot be negative")


    if number ==0 :
        return ""
    s=""
    while(number):
        rem =number%62
        number =number//62
        s+=CHARSET[rem]

    s=s[::-1]

    return s