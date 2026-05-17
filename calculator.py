capital = float(input("Enter capital: "))
investment_time = int(input("Enter investment period: "))
interest = float(input("Enter interest rate: "))

g = 1


for g in range(investment_time):

    if interest == 1.0:     # You can't (You can though), just multiple by 1)
        print("Really man!!!")
        break
    elif interest < 1.0:   # It's normal to have interest being less than 1
        capital = ((capital * interest ) + capital) 
        profit = capital * interest
    else:
        print("Hee baba this is too much")
     

    print(g, capital, "Profit for that month: ", profit)

print("Final capital: ", capital)
