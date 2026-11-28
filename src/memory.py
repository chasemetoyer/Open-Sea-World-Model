def create_memory(rows, columns):
    '''
    Creates a memory of the given rows and columns.
    '''
    memory = [] # Initialize an empty list to store the memory.
    for i in range(rows):
        row = []
        for j in range(columns): 
            row.append(-1) 
        memory.append(row)
    return memory

def update_memory(memory, row, column, observation):
    '''
    Updates the memory at the given row and column with the given observation.
    '''
    memory[row][column] = observation
    return memory