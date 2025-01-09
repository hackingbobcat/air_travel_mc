import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import minimize
from scipy import stats


def poisson(k, lamb):
    """poisson pdf, parameter lamb is the fit parameter"""
    return (lamb**k/factorial(k)) * np.exp(-lamb)

def negative_log_likelihood(params, data):
    ''' better alternative using scipy '''
    return -stats.poisson.logpmf(data, params[0]).sum()


# get poisson deviated random numbers
data = np.random.poisson(1000, 1000)
#sample = stats.skewnorm(50, 1,1000).rvs(600)
# minimize the negative log-Likelihood
sample = stats.exponnorm.rvs(1000,size=600)
#result = minimize(negative_log_likelihood,  # function to minimize
#                  x0=np.ones(1),            # start value
#                  args=(data,),             # additional arguments for function
#                  method='Powell',          # minimization method, see docs
#                  )
# result is a scipy optimize result object, the fit parameters 
# are stored in result.x
#print(result)

K, loc, scale = stats.exponnorm.fit(sample)
print(K, loc, scale)


plt.hist(
    sample, bins=100, density=True
)
xmin, xmax = plt.xlim()
x = np.linspace(xmin, xmax, 100)
p = stats.exponnorm.pdf(x,K, loc, scale)#.rvs(100)
plt.plot(x, p, 'k', linewidth=2)
#plt.legend()
plt.show()