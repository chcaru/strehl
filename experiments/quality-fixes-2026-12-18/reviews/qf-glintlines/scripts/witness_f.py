from scipy import ndimage as nd
thin = lambda y: y-nd.maximum_filter(nd.minimum_filter(y, 5), 5)
